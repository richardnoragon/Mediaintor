"""Paperinator Writer macros. Document data is never interpreted as executable code."""
import functools
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from uuid import uuid4
import uno
import unohelper
from com.sun.star.document import XUndoAction

PROPERTY = 'PaperinatorDocumentV1'
PREFIX = 'paperinator_c_'
BIBLIOGRAPHY = 'paperinator_bibliography'
STYLES = [('apa', 'APA 7'), ('harvard-cite-them-right', 'Cite Them Right Harvard'),
          ('chicago-author-date', 'Chicago 18 author–date'),
          ('chicago-notes-bibliography', 'Chicago 18 notes and bibliography'), ('ieee', 'IEEE')]


def state(doc):
    props = doc.DocumentProperties.UserDefinedProperties
    if props.PropertySetInfo.hasPropertyByName(PROPERTY):
        result = json.loads(props.getPropertyValue(PROPERTY))
        if result.get('version') != 1: raise ValueError('Unsupported Paperinator document version.')
        return result
    return dict(version=1, style='apa', records=[], clusters=[], uncited=[], connection=None)


def save_state(doc, data):
    props = doc.DocumentProperties.UserDefinedProperties
    value = json.dumps(data, ensure_ascii=False)
    if props.PropertySetInfo.hasPropertyByName(PROPERTY): props.setPropertyValue(PROPERTY, value)
    else: props.addProperty(PROPERTY, 128, value)  # REMOVABLE


def invoke(request):
    config = json.loads(Path(__file__).with_name('runtime.json').read_text(encoding='utf-8'))
    # Only extension-installed configuration controls executable paths, never document properties.
    result = subprocess.run([config['python'], '-m', 'mediainator.citation_bridge'],
                            cwd=config['module_root'], input=json.dumps(request), text=True,
                            capture_output=True, timeout=45)
    try: response = json.loads(result.stdout)
    except ValueError: raise ValueError('Paperinator could not start. Rebuild the extension from your current installation.')
    if response.get('error'): raise ValueError(response['error'])
    if result.returncode: raise ValueError('Paperinator could not complete this request.')
    return response


def context():
    doc = XSCRIPTCONTEXT.getDocument()
    if not doc.supportsService('com.sun.star.text.TextDocument'): raise ValueError('Open a Writer document first.')
    if doc.isReadonly(): raise ValueError('This document is read-only.')
    if doc.URL and not doc.URL.lower().endswith('.odt'):
        raise ValueError('Save a working copy as OpenDocument Text (.odt) to preserve linked citations.')
    return doc


def message(doc, text, error=False):
    toolkit = doc.CurrentController.Frame.ContainerWindow.getToolkit()
    kind = uno.Enum('com.sun.star.awt.MessageBoxType', 'ERRORBOX' if error else 'INFOBOX')
    box = toolkit.createMessageBox(doc.CurrentController.Frame.ContainerWindow, kind, 1, 'Paperinator', text)
    box.execute(); box.dispose()


def macro(fn):
    @functools.wraps(fn)
    def wrapped(*args):
        doc = None
        try:
            doc = context(); return fn(doc)
        except Exception as exc:
            if doc is None: doc = XSCRIPTCONTEXT.getDocument()
            message(doc, str(exc), True)
    return wrapped


def choose(doc, title, records, selected=(), multi=False, locator=None):
    ctx = XSCRIPTCONTEXT.getComponentContext(); sm = ctx.ServiceManager
    model = sm.createInstanceWithContext('com.sun.star.awt.UnoControlDialogModel', ctx)
    model.Width = 300; model.Height = 235 if locator is not None else 205; model.Title = title
    def control(service, name, x, y, w, h, **properties):
        obj = model.createInstance('com.sun.star.awt.UnoControl' + service + 'Model')
        obj.PositionX=x; obj.PositionY=y; obj.Width=w; obj.Height=h
        for key, value in properties.items(): setattr(obj, key, value)
        model.insertByName(name, obj)
        return obj
    control('FixedText', 'help', 8, 5, 285, 20, Label='Select sources (Ctrl-click for multiple).' if multi else 'Choose an option.')
    control('ListBox', 'list', 8, 26, 284, 143, StringItemList=tuple(records), MultiSelection=multi,
            SelectedItems=tuple(selected))
    if locator is not None:
        control('FixedText', 'page_label', 8, 174, 150, 12, Label='Page(s), applied to each selected source:')
        control('Edit', 'locator', 165, 172, 125, 15, Text=locator)
    y = 210 if locator is not None else 180
    control('Button', 'ok', 170, y, 58, 16, Label='OK', PushButtonType=1, DefaultButton=True)
    control('Button', 'cancel', 235, y, 58, 16, Label='Cancel', PushButtonType=2)
    dialog = sm.createInstanceWithContext('com.sun.star.awt.UnoControlDialog', ctx); dialog.setModel(model)
    dialog.createPeer(sm.createInstanceWithContext('com.sun.star.awt.Toolkit', ctx), doc.CurrentController.Frame.ContainerWindow)
    try:
        if dialog.execute() != 1: return None
        return (tuple(dialog.getControl('list').getSelectedItemsPos()), dialog.getControl('locator').getText() if locator is not None else '')
    finally: dialog.dispose()


class Runs(HTMLParser):
    """Import citeproc's limited HTML as Writer character and paragraph formatting."""
    def __init__(self, bibliography=False):
        super().__init__(); self.runs=[]; self.styles=[]; self.bibliography=bibliography
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('i', 'em', 'b', 'strong', 'sup', 'sub'): self.styles.append(tag)
        if self.bibliography and tag == 'div' and 'csl-entry' in attrs.get('class', '') and self.runs:
            self.runs.append(('\n', ()))
    def handle_endtag(self, tag):
        if tag in self.styles: self.styles.remove(tag)
        if self.bibliography and tag == 'div' and self.runs and self.runs[-1][0].strip().startswith('['):
            self.runs.append(('\t', ()))
    def handle_data(self, text):
        # citeproc emits indentation around its structural divs, which is not reference text.
        if self.bibliography and not text.strip(): return
        if text: self.runs.append((text, tuple(self.styles)))


def insert_rich(doc, target, name, html, bibliography=False, options=None):
    """Replace exactly one managed range and recreate its bookmark around the new content."""
    text = target.Text; cursor = text.createTextCursorByRange(target)
    if doc.Bookmarks.hasByName(name): doc.Bookmarks.getByName(name).dispose()
    cursor.String = ''; cursor.collapseToStart()
    parser = Runs(bibliography); parser.feed(html)
    # Keep a cursor at the insertion start; insert at its end then select backwards by length.
    count = 0
    for value, styles in parser.runs:
        cursor.CharPosture = uno.Enum('com.sun.star.awt.FontSlant', 'ITALIC' if ('i' in styles or 'em' in styles) else 'NONE')
        cursor.CharWeight = 150.0 if ('b' in styles or 'strong' in styles) else 100.0
        cursor.CharEscapement = 33 if 'sup' in styles else -33 if 'sub' in styles else 0
        text.insertString(cursor, value, False); count += len(value.encode('utf-16-le')) // 2
        cursor.collapseToEnd()
    remaining = count
    while remaining:
        step = min(remaining, 30000)  # XTextCursor.goLeft takes a signed 16-bit count.
        cursor.goLeft(step, True); remaining -= step
    if bibliography and options:
        cursor.ParaLeftMargin = 635 if options.get('hangingindent') else 0
        cursor.ParaFirstLineIndent = -635 if options.get('hangingindent') else 0
        cursor.ParaBottomMargin = 200 * int(options.get('entryspacing', 0))
        spacing = uno.createUnoStruct('com.sun.star.style.LineSpacing')
        spacing.Mode = 0; spacing.Height = 100 * int(options.get('linespacing', 1))
        cursor.ParaLineSpacing = spacing
    mark = doc.createInstance('com.sun.star.text.Bookmark'); mark.Name = name
    text.insertTextContent(cursor, mark, True)
    return mark


def ordered_clusters(doc, data):
    alive = []
    for cluster in data['clusters']:
        name = PREFIX + cluster['citationID']
        if doc.Bookmarks.hasByName(name):
            anchor = doc.Bookmarks.getByName(name).Anchor
            if anchor.String or footnote_for(doc, name + '_note') is not None:
                alive.append(cluster)
    def compare(a, b):
        ar = doc.Bookmarks.getByName(PREFIX + a['citationID']).Anchor
        br = doc.Bookmarks.getByName(PREFIX + b['citationID']).Anchor
        # All source-position bookmarks live in the main body, including footnote citations.
        return -doc.Text.compareRegionStarts(ar, br)
    return sorted(alive, key=functools.cmp_to_key(compare))


def footnote_for(doc, content_name):
    if not doc.Bookmarks.hasByName(content_name): return None
    anchor = doc.Bookmarks.getByName(content_name).Anchor
    for i in range(doc.Footnotes.Count):
        note = doc.Footnotes.getByIndex(i)
        try:
            note.createTextCursorByRange(anchor)
            return note
        except Exception: pass
    return None


def apply_render(doc, data, result):
    for cluster, html in zip(data['clusters'], result['citations']):
        name = PREFIX + cluster['citationID']; content_name = name + '_note'
        main = doc.Bookmarks.getByName(name).Anchor
        note = footnote_for(doc, content_name)
        if result['noteStyle']:
            if note is None:
                cursor = doc.Text.createTextCursorByRange(main)
                doc.Bookmarks.getByName(name).dispose(); cursor.String = ''; cursor.collapseToStart()
                note = doc.createInstance('com.sun.star.text.Footnote')
                doc.Text.insertTextContent(cursor, note, False)
                marker = doc.createInstance('com.sun.star.text.Bookmark'); marker.Name = name
                doc.Text.insertTextContent(note.Anchor, marker, True)
                target = note.createTextCursor()
            else: target = doc.Bookmarks.getByName(content_name).Anchor
            insert_rich(doc, target, content_name, html)
        else:
            if note is not None:
                cursor = doc.Text.createTextCursorByRange(main); cursor.collapseToStart()
                doc.Bookmarks.getByName(name).dispose(); note.dispose()
                insert_rich(doc, cursor, name, html)
            else: insert_rich(doc, main, name, html)
    if doc.Bookmarks.hasByName(BIBLIOGRAPHY):
        insert_rich(doc, doc.Bookmarks.getByName(BIBLIOGRAPHY).Anchor, BIBLIOGRAPHY,
                    ''.join(result['bibliography']) or 'No references.', True, result['bibliographyOptions'])
    data['records'] = result['records']; data['uncited'] = result['uncited']; save_state(doc, data)


class MetadataUndo(unohelper.Base, XUndoAction):
    """Writer does not put custom document properties on its native undo stack."""
    def __init__(self, doc, title):
        self.doc = doc; self.title = title; self.Title = title
        props = doc.DocumentProperties.UserDefinedProperties
        self.before = props.getPropertyValue(PROPERTY) if props.PropertySetInfo.hasPropertyByName(PROPERTY) else None
        self.after = self.before
    def getTitle(self): return self.title
    def restore(self, value):
        props = self.doc.DocumentProperties.UserDefinedProperties
        present = props.PropertySetInfo.hasPropertyByName(PROPERTY)
        if value is None:
            if present: props.removeProperty(PROPERTY)
        elif present: props.setPropertyValue(PROPERTY, value)
        else: props.addProperty(PROPERTY, 128, value)
    def undo(self): self.restore(self.before)
    def redo(self): self.restore(self.after)
    def capture(self):
        props = self.doc.DocumentProperties.UserDefinedProperties
        self.after = props.getPropertyValue(PROPERTY) if props.PropertySetInfo.hasPropertyByName(PROPERTY) else None


def transaction(doc, title, action):
    """One undo action includes text, bookmarks and embedded reference state."""
    undo = doc.UndoManager; metadata = MetadataUndo(doc, title)
    undo.enterUndoContext(title); doc.lockControllers()
    try:
        undo.addUndoAction(metadata)
        action(); metadata.capture()
    except Exception:
        undo.leaveUndoContext()
        if undo.isUndoPossible() and undo.CurrentUndoActionTitle == title: undo.undo()
        raise
    else: undo.leaveUndoContext()
    finally: doc.unlockControllers()


def refresh_data(doc, data):
    data['clusters'] = ordered_clusters(doc, data)
    if data['style'] == 'chicago-notes-bibliography':
        managed = [footnote_for(doc, PREFIX + c['citationID'] + '_note') for c in data['clusters']]
        for index, cluster in enumerate(data['clusters']):
            anchor = doc.Bookmarks.getByName(PREFIX + cluster['citationID']).Anchor
            before = 0
            for n in range(doc.Footnotes.Count):
                note = doc.Footnotes.getByIndex(n)
                if note not in managed and doc.Text.compareRegionStarts(note.Anchor, anchor) > 0:
                    before += 1
            cluster['noteIndex'] = index + 1 + before
    return invoke(dict(action='render', **data))


def report_warnings(doc, result):
    if result.get('warnings'): message(doc, '\n'.join(result['warnings'][:25]))


@macro
def Connect(doc):
    ctx = XSCRIPTCONTEXT.getComponentContext()
    picker = ctx.ServiceManager.createInstanceWithContext('com.sun.star.ui.dialogs.FilePicker', ctx)
    picker.appendFilter('Paperinator connection', '*.json')
    try:
        if picker.execute() != 1: return
        path = uno.fileUrlToSystemPath(picker.getFiles()[0])
    finally: picker.dispose()
    connection = json.loads(Path(path).read_text(encoding='utf-8'))
    invoke(dict(action='catalog', connection=connection))  # Validate before touching document state.
    data = state(doc); data['connection'] = connection
    transaction(doc, 'Connect Paperinator library', lambda: save_state(doc, data))
    message(doc, 'Library connected. Use Paperinator → Insert or edit citation.')


@macro
def InsertCitation(doc):
    data = state(doc)
    current = doc.CurrentController.ViewCursor
    editing = None
    for cluster in data['clusters']:
        name = PREFIX + cluster['citationID']
        for key in (name, name + '_note'):
            if doc.Bookmarks.hasByName(key):
                anchor = doc.Bookmarks.getByName(key).Anchor
                try:
                    text = anchor.Text
                    if text.compareRegionStarts(anchor, current) >= 0 and text.compareRegionEnds(anchor, current) <= 0:
                        editing = cluster; break
                except Exception: pass
        if editing: break
    catalog = invoke(dict(action='catalog', connection=data.get('connection'), records=data['records']))
    records = sorted(catalog['records'], key=lambda r: r['title'].casefold())
    if not records: raise ValueError('Connect a Paperinator library first.')
    existing = {i['id'] for i in editing['citationItems']} if editing else set()
    locator = editing['citationItems'][0].get('locator', '') if editing else ''
    selection = choose(doc, 'Edit citation' if editing else 'Insert citation',
                       [r['title'] + ' — ' + '; '.join(n.get('family', n.get('literal', '')) for n in r.get('author', []))
                        for r in records], [i for i, r in enumerate(records) if r['id'] in existing], True, locator)
    if selection is None: return
    indexes, locator = selection
    if not indexes: raise ValueError('Select at least one source.')
    chosen = [records[i] for i in indexes]
    items = [{'id': r['id'], **({'locator': locator.strip(), 'label': 'page'} if locator.strip() else {})} for r in chosen]
    if editing:
        editing['citationItems'] = items
    else:
        if current.Text != doc.Text: raise ValueError('Insert new citations in the document body. Chicago notes are created automatically.')
        editing = dict(citationID=uuid4().hex, citationItems=items); data['clusters'].append(editing)
    old = {r['id']: r for r in data['records']}; old.update({r['id']: r for r in chosen}); data['records'] = list(old.values())
    def apply():
        name = PREFIX + editing['citationID']
        if not doc.Bookmarks.hasByName(name): insert_rich(doc, current, name, '[citation]')
        result = refresh_data(doc, data); apply_render(doc, data, result)
        report_warnings(doc, result)
    transaction(doc, 'Insert or edit Paperinator citation', apply)


@macro
def Refresh(doc):
    data = state(doc); result = refresh_data(doc, data)
    transaction(doc, 'Refresh Paperinator citations', lambda: apply_render(doc, data, result))
    report_warnings(doc, result)


@macro
def SetStyle(doc):
    data = state(doc)
    choice = choose(doc, 'Citation style', [label for _, label in STYLES], [next(i for i, (key, _) in enumerate(STYLES) if key == data['style'])])
    if choice is None or not choice[0]: return
    data['style'] = STYLES[choice[0][0]][0]
    result = refresh_data(doc, data)
    transaction(doc, 'Change Paperinator citation style', lambda: apply_render(doc, data, result))
    report_warnings(doc, result)


@macro
def InsertBibliography(doc):
    data = state(doc)
    if not data.get('connection') and not data['records']: raise ValueError('Connect a library or insert citations first.')
    catalog = invoke(dict(action='catalog', connection=data.get('connection'), records=data['records']))
    options = [('Cited sources only', [], {'kind': 'cited'})]
    connection = data.get('connection') or {}
    options.append(('Checked papers saved with the connection', connection.get('selected_ids', []), {'kind': 'checked'}))
    options.extend(('Project: ' + p['name'], p['ids'], {'kind': 'project', 'id': p['id']}) for p in catalog.get('projects', []))
    choice = choose(doc, 'Bibliography sources', [option[0] for option in options])
    if choice is None or not choice[0]: return
    data['uncited'] = options[choice[0][0]][1]
    data['bibliography_scope'] = options[choice[0][0]][2]
    by_id = {r['id']: r for r in data['records']}; by_id.update({r['id']: r for r in catalog['records'] if r['id'] in data['uncited']})
    data['records'] = list(by_id.values())
    result = refresh_data(doc, data)
    def apply():
        if not doc.Bookmarks.hasByName(BIBLIOGRAPHY):
            target = doc.CurrentController.ViewCursor
            if target.Text != doc.Text: raise ValueError('Place the bibliography in the document body.')
            insert_rich(doc, target, BIBLIOGRAPHY, 'Bibliography')
        apply_render(doc, data, result)
    transaction(doc, 'Insert Paperinator bibliography', apply); report_warnings(doc, result)


@macro
def Disconnect(doc):
    data = state(doc); data['connection'] = None
    transaction(doc, 'Disconnect Paperinator library', lambda: save_state(doc, data))
    message(doc, 'Disconnected. Refresh now uses the references embedded in this document. Connect again to reload library metadata.')


g_exportedScripts = (Connect, InsertCitation, InsertBibliography, SetStyle, Refresh, Disconnect)
