"""Local CSL citation service. No Qt, network requests, or library ownership changes."""
from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess

ASSETS = Path(__file__).with_name('citation_assets')
STYLES = {
    'apa': 'APA 7',
    'harvard-cite-them-right': 'Cite Them Right Harvard',
    'chicago-author-date': 'Chicago 18 — author–date',
    'chicago-notes-bibliography': 'Chicago 18 — notes and bibliography',
    'ieee': 'IEEE',
}
TYPE_MAP = {'Research paper': 'article-journal', 'Conference paper': 'paper-conference',
            'Proceedings': 'book', 'Thesis or dissertation': 'thesis', 'Technical report': 'report',
            'White paper': 'report', 'Dataset': 'dataset', 'Book chapter': 'chapter',
            'Standard or specification': 'standard', 'Web resource': 'webpage', 'Other': 'document'}


def person(value):
    """Comma-separated family/given names; unseparated personal names split at last space."""
    value = value.strip()
    if value.startswith('{') and value.endswith('}'):
        return {'literal': value[1:-1]}
    if ',' in value:
        family, given = value.split(',', 1)
        return {'family': family.strip(), 'given': given.strip()}
    given, _, family = value.rpartition(' ')
    return {'family': family or value, **({'given': given} if given else {})}


def name_text(name):
    return name.get('literal') or ', '.join(filter(None, (name.get('family'), name.get('given'))))


def item_record(item):
    metadata = item.catalog_metadata or {}
    result = deepcopy(metadata.get('citation', {}))
    result.update(id='paper:' + item.id, title=item.title)
    result.setdefault('type', TYPE_MAP[item.type])
    if [name_text(n) for n in result.get('author', [])] != list(item.authors):
        result['author'] = [person(a) for a in item.authors]
    version = item.preferred_version
    year = (version.year if version else None) or item.year
    if year:
        previous = result.get('issued', {}).get('date-parts', [[]])[0]
        result['issued'] = {'date-parts': [[year] + (previous[1:] if previous and previous[0] == year else [])]}
    else:
        result.pop('issued', None)
    for field, value in [('DOI', (version.doi if version else '') or item.doi), ('URL', item.url),
                         ('container-title', (version.venue if version else '') or item.venue)]:
        if value: result[field] = value
        else: result.pop(field, None)
    for source, target in [('volume', 'volume'), ('issue', 'issue'), ('pages', 'page'),
                           ('publisher', 'publisher'), ('publisher_place', 'publisher-place'),
                           ('edition', 'edition'), ('language', 'language')]:
        if metadata.get(source): result[target] = str(metadata[source])
    for scheme, value in item.identifiers:
        if scheme.upper() in ('ISBN', 'ISSN'): result[scheme.upper()] = value
    return result


def missing_fields(record):
    result = [label for key, label in [('title', 'title'), ('author', 'author'), ('issued', 'publication date')]
              if not record.get(key)]
    if record.get('type') in ('article-journal', 'paper-conference', 'chapter') and not record.get('container-title'):
        result.append('journal / proceedings / book title')
    return result


def validate_records(records):
    if not isinstance(records, list) or len(records) > 10000:
        raise ValueError('Expected at most 10,000 CSL reference objects.')
    ids = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get('title'), str) or not record['title'].strip():
            raise ValueError(f'Reference {index + 1} needs a title.')
        record['id'] = str(record.get('id') or f'import-{index + 1}')
        if record['id'] in ids: raise ValueError('Duplicate reference ID: ' + record['id'])
        ids.add(record['id'])
        if not isinstance(record.get('type', 'document'), str): raise ValueError('Invalid CSL type.')
        record.setdefault('type', 'document')
        for key in ('author', 'editor', 'translator'):
            if key in record and (not isinstance(record[key], list) or any(
                    not isinstance(n, dict) or not any(isinstance(n.get(k), str) and n[k] for k in ('literal', 'family', 'given'))
                    or any(not isinstance(v, str) for v in n.values()) for n in record[key])):
                raise ValueError(f'Invalid {key} names in {record["title"]}.')
        for key in ('issued', 'accessed'):
            if key in record:
                date = record[key]
                if not isinstance(date, dict): raise ValueError('Invalid CSL date.')
                if 'date-parts' in date and (not isinstance(date['date-parts'], list) or not date['date-parts']
                        or any(not isinstance(part, list) or not part or len(part) > 3
                               or any(type(n) is not int for n in part) for part in date['date-parts'])):
                    raise ValueError('Invalid CSL date-parts.')
    return records


def parse_references(path):
    path = Path(path)
    if path.stat().st_size > 15_000_000: raise ValueError('Reference file exceeds 15 MB.')
    text = path.read_text(encoding='utf-8-sig')
    if path.suffix.lower() in ('.json', '.csljson'):
        records = json.loads(text)
    elif path.suffix.lower() in ('.bib', '.bibtex'):
        try:
            import bibtexparser
        except ImportError as exc:
            raise ValueError('BibTeX import requires bibtexparser>=1.4,<2 in the application Python environment. Install the project dependencies and retry.') from exc
        from bibtexparser.bparser import BibTexParser
        from bibtexparser.customization import convert_to_unicode
        parser = BibTexParser(common_strings=True)
        parser.ignore_nonstandard_types = False
        parser.customization = convert_to_unicode
        database = bibtexparser.loads(text, parser=parser)
        if not database.entries or len(database.entries) != len(re.findall(r'(?i)@(?!comment\b|string\b|preamble\b)\w+\s*[{(]', text)):
            raise ValueError('Could not parse every BibTeX entry; correct the file before importing.')
        mapping = {'article': 'article-journal', 'inproceedings': 'paper-conference', 'conference': 'paper-conference',
                   'book': 'book', 'incollection': 'chapter', 'inbook': 'chapter', 'phdthesis': 'thesis',
                   'mastersthesis': 'thesis', 'techreport': 'report', 'misc': 'document', 'online': 'webpage'}
        records = []
        for entry in database.entries:
            r = {'id': entry['ID'], 'type': mapping.get(entry['ENTRYTYPE'], 'document'), 'title': entry.get('title', '')}
            for key in ('author', 'editor'):
                if entry.get(key): r[key] = [person(n) for n in re.split(r'\s+and\s+', entry[key])]
            for source, target in [('journal', 'container-title'), ('booktitle', 'container-title'), ('doi', 'DOI'),
                                   ('url', 'URL'), ('pages', 'page'), ('number', 'issue'), ('volume', 'volume'),
                                   ('publisher', 'publisher'), ('address', 'publisher-place'), ('edition', 'edition'), ('isbn', 'ISBN')]:
                if entry.get(source): r[target] = entry[source]
            if entry.get('year'):
                match = re.fullmatch(r'\d{1,4}', entry['year'])
                if not match: raise ValueError('Invalid BibTeX publication year.')
                r['issued'] = {'date-parts': [[int(match[0])]]}
            records.append(r)
    elif path.suffix.lower() == '.ris':
        records, entry, last = [], None, None
        def finish(e):
            types = {'JOUR': 'article-journal', 'BOOK': 'book', 'CHAP': 'chapter', 'CONF': 'paper-conference',
                     'THES': 'thesis', 'RPRT': 'report', 'ELEC': 'webpage', 'DATA': 'dataset', 'STAND': 'standard'}
            r = {'id': e.get('ID', [str(len(records) + 1)])[0], 'type': types.get(e['TY'][0], 'document')}
            for tags, field in [(('TI', 'T1'), 'title'), (('JO', 'JF', 'T2'), 'container-title'), (('DO',), 'DOI'),
                                (('UR',), 'URL'), (('VL',), 'volume'), (('IS',), 'issue'), (('PB',), 'publisher'),
                                (('CY',), 'publisher-place'), (('SN',), 'ISBN')]:
                value = next((e[t][0] for t in tags if t in e), '')
                if value: r[field] = value
            authors = e.get('AU', e.get('A1', []))
            if authors: r['author'] = [person(n) for n in authors]
            if e.get('A2'): r['editor'] = [person(n) for n in e['A2']]
            if e.get('SP'): r['page'] = e['SP'][0] + ('–' + e['EP'][0] if e.get('EP') else '')
            date = e.get('PY', e.get('Y1', ['']))[0]
            if date:
                if not re.match(r'^\d{4}', date): raise ValueError('Invalid RIS publication year.')
                r['issued'] = {'date-parts': [[int(date[:4])]]}
            return r
        for line in text.splitlines():
            if not line.strip(): continue
            match = re.match(r'^([A-Z0-9]{2})  - ?(.*)$', line)
            if not match:
                if entry is not None and last and line.startswith(' '): entry[last][-1] += ' ' + line.strip(); continue
                raise ValueError('Malformed RIS line: ' + line[:80])
            tag, value = match.groups()
            if tag == 'TY':
                if entry is not None: raise ValueError('RIS entry missing ER terminator.')
                entry = {}
            if entry is None: raise ValueError('RIS entry must start with TY.')
            if tag == 'ER':
                records.append(finish(entry)); entry = None; last = None
            else:
                entry.setdefault(tag, []).append(value.strip()); last = tag
        if entry is not None: raise ValueError('RIS entry missing ER terminator.')
    else:
        raise ValueError('Choose a BibTeX (.bib), RIS (.ris), or CSL JSON (.json) file.')
    if not records: raise ValueError('No reference records found.')
    return validate_records(records)


def import_fields(record):
    from .paper_model import clean_doi
    year = record.get('issued', {}).get('date-parts', [[None]])[0][0]
    reverse = {v: k for k, v in TYPE_MAP.items()}
    return dict(type=reverse.get(record['type'], 'Other'), title=record['title'],
                authors=[name_text(n) for n in record.get('author', [])], year=year,
                venue=record.get('container-title', ''), doi=clean_doi(record.get('DOI', '')),
                url=record.get('URL', ''), identifiers=[[k, record[k]] for k in ('ISBN', 'ISSN') if record.get(k)],
                catalog_metadata={'citation': deepcopy(record)})


def render(records, clusters=(), style='apa', uncited=()):
    """Render the entire document together, including disambiguation and subsequent notes."""
    if style not in STYLES: raise ValueError('Unsupported citation style.')
    node = shutil.which('node')
    if not node: raise ValueError('Install Node.js to format citations (the bundled CSL processor runs locally).')
    records = validate_records(deepcopy(list(records)))
    ids = {r['id'] for r in records}
    for cluster in clusters:
        if not cluster.get('citationItems'): raise ValueError('A citation must contain at least one reference.')
        if any(str(i.get('id')) not in ids for i in cluster['citationItems']):
            raise ValueError('A citation refers to a missing source; reconnect its library or restore its embedded record.')
    if any(str(i) not in ids for i in uncited): raise ValueError('Unknown bibliography source.')
    request = dict(records=records, clusters=list(clusters), style=style, uncited=list(uncited))
    process = subprocess.run([node, str(ASSETS / 'render.cjs')], input=json.dumps(request),
                             text=True, capture_output=True, timeout=30)
    if process.returncode: raise ValueError('Citation formatting failed: ' + process.stderr[-1000:])
    return json.loads(process.stdout)


class PlainText(HTMLParser):
    def __init__(self): super().__init__(); self.parts = []
    def handle_data(self, data): self.parts.append(data)


def plain(html):
    parser = PlainText(); parser.feed(html); return ''.join(parser.parts)
