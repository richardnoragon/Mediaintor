"""Shared assistance dialogs. Guidance observes user input; it never simulates it."""
from pathlib import Path
import time
from urllib.parse import urlencode
from PyQt6.QtCore import Qt, QObject, QEvent, QTimer, QUrl, QRect, QRectF, QPoint
from PyQt6.QtGui import QAction, QKeySequence, QPainter, QColor, QPainterPath, QDesktopServices
from PyQt6.QtWidgets import (QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QCheckBox, QComboBox, QLineEdit, QListWidget, QListWidgetItem,
    QTextBrowser, QPlainTextEdit, QFileDialog, QMessageBox, QAbstractButton,
    QAbstractItemView, QMenu, QFormLayout)
from .assistance_core import NAMES, DESCRIPTIONS, CONTROL_TEXT, Preferences, active_module, bindings, tasks
from .assistance_content import Article, articles, search
from .help_ui import HelpDialog


class HelpCenter(HelpDialog):
    def __init__(self, service, topic='User guide'):
        self.service = service
        super().__init__(service.hub, topic, module=service.module)
        self.setWindowTitle('Help — ' + NAMES[self.module]); self.resize(950, 750)
        self.catalog = articles()
        self.topic_ids = {'User guide': 'guide:' + self.module, 'Installation and upgrades': 'Installation and upgrades', 'Troubleshooting': 'Troubleshooting'}
        self.topics.blockSignals(True)
        for article in self.catalog:
            if article.id != 'guide:' + self.module and article.id not in self.topic_ids.values():
                self.topics.addItem(article.title); self.topic_ids[article.title] = article.id
        self.topics.blockSignals(False)
        for button in self.findChildren(QPushButton):
            if button.text() == 'Contact developer': button.setText('Report Problem')
        self.history = []; self.position = -1; self.record_history = True
        bar = QHBoxLayout()
        self.global_search = QLineEdit(); self.global_search.setPlaceholderText('Search all installed help, tasks and module guides…')
        self.global_search.setAccessibleName('Search all help'); bar.addWidget(self.global_search)
        self.scope = QComboBox(); self.scope.addItems(['All modules', 'This module and shared help']); bar.addWidget(self.scope)
        self.layout().insertLayout(0, bar)
        self.results = QListWidget(); self.results.setAccessibleName('Help search results'); self.results.setMaximumHeight(160)
        self.layout().insertWidget(1, self.results); self.results.hide()
        self.global_search.textChanged.connect(self.search_all); self.scope.currentIndexChanged.connect(self.search_all)
        self.global_search.returnPressed.connect(lambda: self.open_result(self.results.currentItem()) if self.results.currentItem() else None)
        self.results.itemActivated.connect(self.open_result); self.results.itemClicked.connect(self.open_result)
        nav = QHBoxLayout()
        self.back = QPushButton('Back'); self.back.clicked.connect(lambda: self.move_history(-1)); nav.addWidget(self.back)
        self.forward = QPushButton('Forward'); self.forward.clicked.connect(lambda: self.move_history(1)); nav.addWidget(self.forward)
        for title, ident in (('Getting started', 'getting-started'), ('Learning center', 'learning'),
                             ('Guided tasks', 'tasks'), ('Shortcuts', 'reference'), ('Release notes', 'release-notes')):
            button = QPushButton(title); button.clicked.connect(lambda checked=False, key=ident: self.open_id(key)); nav.addWidget(button)
        self.layout().insertLayout(2, nav)
        self.open_id('guide:' + self.module)
        self.search_shortcut = QAction(self); self.search_shortcut.setShortcut('Ctrl+F')
        self.search_shortcut.triggered.connect(self.search.setFocus); self.addAction(self.search_shortcut)

    def search_all(self, *_):
        self.results.clear(); query = self.global_search.text().strip()
        self.results.setVisible(bool(query))
        if not query: return
        matches = search(query, self.module, self.catalog)
        for article in matches:
            if self.scope.currentIndex() and article.module not in ('hub', self.module): continue
            item = QListWidgetItem(article.title); item.setData(Qt.ItemDataRole.UserRole, article.id); self.results.addItem(item)
        if not self.results.count(): self.notice.setText('No matching articles. Try a task, feature name or shorter term.')
        else: self.results.setCurrentRow(0)

    def open_result(self, item): self.open_id(item.data(Qt.ItemDataRole.UserRole))

    def open_id(self, ident):
        article = next((a for a in self.catalog if a.id == ident), None)
        if article: self.display(article)

    def display(self, article):
        if self.record_history:
            self.history = self.history[:self.position + 1] + [article]; self.position = len(self.history) - 1
        self.browser.setMarkdown(article.body)
        label = next((title for title, ident in self.topic_ids.items() if ident == article.id), None)
        if label:
            self.topics.blockSignals(True); self.topics.setCurrentText(label); self.topics.blockSignals(False)
        if article.id.startswith('guide:'):
            from .help_ui import guide_path
            self.current_path = guide_path(article.module).resolve()
        self.notice.setText('Offline help · ' + article.title)
        self.back.setEnabled(self.position > 0); self.forward.setEnabled(self.position + 1 < len(self.history))

    def move_history(self, delta):
        position = self.position + delta
        if not 0 <= position < len(self.history): return
        self.position = position; self.record_history = False
        self.display(self.history[position]); self.record_history = True

    def show_topic(self, topic):
        if hasattr(self, 'topic_ids'):
            self.open_id(self.topic_ids.get(topic, topic))
        else:
            super().show_topic(topic)

    def follow_link(self, url):
        if url.toString().startswith('#'):
            self.browser.scrollToAnchor(url.fragment()); return
        from urllib.parse import unquote
        from .help_ui import guide_path, GUIDES
        if url.scheme() not in ('', 'file'):
            self.notice.setText('External link: use an explicit external action to open it.'); return
        target = Path(unquote(url.path()))
        target = (target if target.is_absolute() else self.current_path.parent / target).resolve()
        module = next((m for m in GUIDES if guide_path(m).resolve() == target), None)
        if module is None:
            self.notice.setText('This link is not an installed module or Hub guide.'); return
        self.open_id('guide:' + module)
        if url.fragment(): self.browser.scrollToAnchor(url.fragment())

    def contact_developer(self): self.service.report_problem()


class WelcomeDialog(QDialog):
    def __init__(self, service, module=None):
        super().__init__(service.hub); self.service = service; self.module = module or service.module; self.completed = False
        self.setWindowTitle('Getting started — ' + NAMES[self.module]); self.resize(600, 430)
        layout = QVBoxLayout(self)
        self.pages = (
            ('Welcome to ' + NAMES[self.module], DESCRIPTIONS[self.module] + '\nChoose isolated practice or explicitly work with your configured collection. You can skip and replay this introduction.'),
            ('Understand the basics', 'A profile holds preferences. Catalogs contain records; attached or linked files are separate. Workspaces remember layouts and selections, not full library backups. Each module’s User guide explains its own model.'),
            ('Create or explore something', 'Use Guided Tasks for module-specific requirements and controls. Practice launches a separate synthetic profile; My collection uses your current catalog and normal confirmation dialogs.'),
            ('Find what you created', 'Search narrows the current view. Checked items and the highlighted item may serve different actions. Clear filters if something seems missing; check the selected catalog and Trash too.'),
            ('Help is always available', 'F1 opens context help. Ctrl+Shift+H searches installed guides. Ctrl+Shift+P finds commands. Tours, guided tasks, troubleshooting and the learning center can be replayed from Help.'),
        )
        self.index = 0; self.heading = QLabel(); self.heading.setWordWrap(True); font = self.heading.font(); font.setPointSize(font.pointSize() + 3); font.setBold(True); self.heading.setFont(font); layout.addWidget(self.heading)
        self.text = QLabel(); self.text.setWordWrap(True); self.text.setAlignment(Qt.AlignmentFlag.AlignTop); layout.addWidget(self.text, 1)
        row = QHBoxLayout(); layout.addLayout(row)
        for label, callback in (('Isolated practice…', service.practice), ('My collection…', service.guided_tasks)):
            button = QPushButton(label); button.clicked.connect(lambda checked=False, fn=callback: self.choose(fn)); row.addWidget(button)
        row = QHBoxLayout(); layout.addLayout(row)
        self.previous = QPushButton('Back'); self.previous.clicked.connect(lambda: self.change(-1)); row.addWidget(self.previous)
        self.next = QPushButton('Next'); self.next.clicked.connect(lambda: self.change(1)); row.addWidget(self.next)
        skip = QPushButton('Skip'); skip.clicked.connect(self.reject); row.addWidget(skip)
        self.refresh()

    def choose(self, callback):
        self.reject(); callback()

    def change(self, delta):
        if self.index == len(self.pages) - 1 and delta > 0:
            self.completed = True; self.accept(); return
        self.index = max(0, min(self.index + delta, len(self.pages) - 1)); self.refresh()

    def refresh(self):
        title, text = self.pages[self.index]; self.heading.setText(f'{self.index + 1}/{len(self.pages)} · {title}')
        self.text.setText(text); self.previous.setEnabled(self.index > 0)
        self.next.setText('Finish' if self.index == len(self.pages) - 1 else 'Next')

    def done(self, result):
        try: previously_completed = self.service.preferences(self.module).read().get('onboarding_completed', False)
        except ValueError: previously_completed = False
        self.service.save_preferences(self.module, onboarding_dismissed=True, onboarding_completed=previously_completed or self.completed, last_tip=time.time())
        super().done(result)


class Spotlight(QWidget):
    def __init__(self, parent):
        super().__init__(parent); self.hole = QRect()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAccessibleName('Tour highlight; instructions are in the tour window')

    def paintEvent(self, event):
        painter = QPainter(self); path = QPainterPath(); path.addRect(QRectF(self.rect()))
        path.addRoundedRect(QRectF(self.hole), 5, 5); path.setFillRule(Qt.FillRule.OddEvenFill)
        painter.fillPath(path, QColor(0, 0, 0, 105)); painter.setPen(QColor('#58b9ff')); painter.drawRoundedRect(self.hole, 5, 5)


class TourDialog(QDialog):
    def __init__(self, service, steps, interactive=False, title='Feature Tour', completion=''):
        super().__init__(service.hub); self.service = service; self.module = service.module
        self.steps = tuple(steps); self.completion = completion; self.index = 0; self.connection = None
        self.observed = set(); self.target = None; self.setWindowTitle(title + ' — ' + NAMES[self.module]); self.resize(600, 360)
        layout = QVBoxLayout(self)
        self.mode = QComboBox(); self.mode.addItems(['Explanatory: Next / Back', 'Interactive: follow my actions'])
        self.mode.setCurrentIndex(int(interactive)); self.mode.currentIndexChanged.connect(self.render_step); layout.addWidget(self.mode)
        self.heading = QLabel(); self.heading.setWordWrap(True); font = self.heading.font(); font.setPointSize(font.pointSize() + 3); font.setBold(True); self.heading.setFont(font); layout.addWidget(self.heading)
        self.text = QLabel(); self.text.setWordWrap(True); self.text.setAlignment(Qt.AlignmentFlag.AlignTop); layout.addWidget(self.text, 1)
        self.status = QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.confirm = QCheckBox('I verified the result described above.'); self.confirm.toggled.connect(self.update_next); layout.addWidget(self.confirm)
        row = QHBoxLayout(); layout.addLayout(row)
        self.back = QPushButton('Back'); self.back.clicked.connect(lambda: self.change(-1)); row.addWidget(self.back)
        self.reveal = QPushButton('Show control'); self.reveal.clicked.connect(self.show_control); row.addWidget(self.reveal)
        self.next = QPushButton('Next'); self.next.clicked.connect(lambda: self.change(1)); row.addWidget(self.next)
        help_button = QPushButton('Related help'); help_button.clicked.connect(lambda: service.open_help('tasks' if completion else 'guide:' + self.module)); row.addWidget(help_button)
        stop = QPushButton('Stop guidance'); stop.clicked.connect(self.reject); row.addWidget(stop)
        self.spotlight = Spotlight(service.hub)
        self.timer = QTimer(self); self.timer.setInterval(150); self.timer.timeout.connect(self.position_highlight); self.timer.start()
        self.render_step()

    def disconnect_target(self):
        if self.connection:
            signal, callback = self.connection
            try: signal.disconnect(callback)
            except (TypeError, RuntimeError): pass
            self.connection = None

    def render_step(self, *_):
        self.disconnect_target(); self.spotlight.hide(); self.confirm.setChecked(False)
        key = self.steps[self.index]
        self.target = bindings(self.service.hub, self.module).get(key)
        title, text = CONTROL_TEXT.get(key, ('Choose a module', 'Select a module tile. A running module is focused; a closed one starts in its own window.'))
        if key == 'verify': title, text = 'Verify the outcome', self.completion
        self.heading.setText(f'{self.index + 1}/{len(self.steps)} · {title}'); self.text.setText(text)
        self.confirm.setVisible(key == 'verify'); self.back.setEnabled(self.index > 0)
        self.reveal.setEnabled(self.target is not None)
        self.status.setText('Read the instruction, then use Next.' if not self.mode.currentIndex() else 'Use the highlighted control yourself. No clicks or writes are performed for you.')
        if self.target is None and key != 'verify': self.status.setText('This control is unavailable in the current view. Open the relevant module, or use explanatory mode and the module guide.')
        if self.target is not None:
            if not self.target.isEnabled(): self.status.setText('Action unavailable: check catalog configuration, selection, Trash, active operations and runtime compatibility. Existing guards remain in effect.')
            signal = self.signal_for(self.target)
            if signal:
                def observed(*_):
                    self.observed.add(self.index); self.status.setText('Control action observed. Check its result; opening a dialog does not confirm a successful save or import.')
                    self.update_next()
                    if self.mode.currentIndex() and self.index + 1 < len(self.steps):
                        expected = self.index
                        QTimer.singleShot(200, lambda: self.advance_if_current(expected))
                signal.connect(observed); self.connection = signal, observed
        self.next.setText('Finish' if self.index == len(self.steps) - 1 else 'Next')
        self.update_next(); self.position_highlight()

    @staticmethod
    def signal_for(target):
        if isinstance(target, QAction): return target.triggered
        if isinstance(target, QAbstractButton): return target.clicked
        if isinstance(target, QLineEdit): return target.textEdited
        if isinstance(target, QComboBox): return target.activated
        if isinstance(target, QAbstractItemView): return target.clicked
        return None

    def advance_if_current(self, expected):
        if self.isVisible() and self.index == expected: self.change(1)

    def update_next(self, *_):
        verify = self.steps[self.index] == 'verify'
        allowed = self.confirm.isChecked() if verify else not self.mode.currentIndex() or self.index in self.observed
        self.next.setEnabled(allowed)

    def change(self, delta):
        if delta > 0 and not self.next.isEnabled(): return
        if delta > 0 and self.index == len(self.steps) - 1: self.accept(); return
        self.index = max(0, min(self.index + delta, len(self.steps) - 1)); self.render_step()

    def show_control(self):
        target = self.target
        if isinstance(target, QAction):
            menu = next((o for o in target.associatedObjects() if isinstance(o, QMenu)), None)
            if menu:
                menu.popup(self.service.hub.menuBar().mapToGlobal(QPoint(0, self.service.hub.menuBar().height())))
                menu.setActiveAction(target)
        elif isinstance(target, QWidget): target.setFocus(); self.service.hub.raise_()
        self.position_highlight()

    def position_highlight(self):
        try:
            target = self.target
            hub = self.service.hub; self.spotlight.setGeometry(hub.rect())
            if isinstance(target, QAction):
                menu = next((o for o in target.associatedObjects() if isinstance(o, QMenu)), None)
                if menu is None:
                    self.spotlight.hide(); return
                geometry = hub.menuBar().actionGeometry(menu.menuAction())
                if geometry.isEmpty(): self.spotlight.hide(); return
                self.spotlight.hole = QRect(hub.menuBar().mapTo(hub, geometry.topLeft()), geometry.size())
            elif isinstance(target, QWidget) and target.isVisible():
                self.spotlight.hole = QRect(target.mapTo(hub, QPoint(0, 0)), target.size()).adjusted(-3, -3, 3, 3)
            else:
                self.spotlight.hide(); return
            self.spotlight.show(); self.spotlight.raise_(); self.spotlight.update()
        except RuntimeError:
            self.spotlight.hide(); self.target = None; self.status.setText('The target window closed. Stop or replay guidance.')

    def done(self, result):
        self.disconnect_target(); self.timer.stop(); self.spotlight.hide(); self.spotlight.deleteLater()
        super().done(result)


class ReportDialog(QDialog):
    def __init__(self, service):
        super().__init__(service.hub); self.setWindowTitle('Report Problem'); self.resize(750, 530)
        from . import __version__
        self.module = service.module
        layout = QVBoxLayout(self)
        note = QLabel('Review and edit this report. Paths, catalogs, credentials, document content and logs are not collected. Nothing is sent automatically.'); note.setWordWrap(True); layout.addWidget(note)
        self.text = QPlainTextEdit(f'Media-inator {__version__}\nModule: {NAMES[self.module]}\n\nSteps to reproduce:\n1. \n\nExpected behavior:\n\nActual behavior:\n\nEnvironment (please fill in OS / Docker):\n')
        self.text.setAccessibleName('Editable problem report'); layout.addWidget(self.text)
        row = QHBoxLayout(); layout.addLayout(row)
        for label, callback in (('Copy report', self.copy), ('Save report…', self.save), ('Prepare GitHub issue…', self.github), ('Close', self.close)):
            button = QPushButton(label); button.clicked.connect(callback); row.addWidget(button)
        self.notice = QLabel(); self.notice.setWordWrap(True); layout.addWidget(self.notice)

    def copy(self): QApplication.clipboard().setText(self.text.toPlainText()); self.notice.setText('Report copied. Review before sharing.')

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save problem report', 'mediainator-problem.txt', 'Text (*.txt)')
        if not path: return
        try: Path(path).write_text(self.text.toPlainText(), encoding='utf-8'); self.notice.setText('Report saved.')
        except OSError: self.notice.setText('Could not save the report. Choose a writable folder or copy the text.')

    def github(self):
        answer = QMessageBox.question(self, 'Prepare GitHub issue', 'Open an external browser with the reviewed report in a GitHub issue draft? You must submit the issue yourself. The draft text will be included in the URL.',
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
        if answer != QMessageBox.StandardButton.Yes: return
        body = self.text.toPlainText()
        if len(body) > 5000:
            self.notice.setText('Report is too long for a browser draft. Copy it and paste it into a new GitHub issue.'); return
        url = 'https://github.com/richardnoragon/Mediaintor/issues/new?' + urlencode({'title': '[' + NAMES[self.module] + '] Problem report', 'body': body})
        if not QDesktopServices.openUrl(QUrl(url)): self.notice.setText('Could not open the browser. Copy or save the report instead.')


class PaletteDialog(QDialog):
    def __init__(self, service):
        super().__init__(service.hub); self.service = service; self.setWindowTitle('Command palette'); self.resize(760, 510)
        layout = QVBoxLayout(self); self.query = QLineEdit(); self.query.setPlaceholderText('Type a command or help topic…'); self.query.setAccessibleName('Find a command'); layout.addWidget(self.query)
        self.results = QListWidget(); self.results.setAccessibleName('Commands and help topics'); layout.addWidget(self.results)
        self.notice = QLabel('Select an enabled command. Existing confirmations and prerequisites still apply.'); self.notice.setWordWrap(True); layout.addWidget(self.notice)
        self.query.textChanged.connect(self.refresh); self.results.itemActivated.connect(self.run)
        self.query.returnPressed.connect(lambda: self.run(self.results.currentItem()))
        run = QPushButton('Run selected'); run.clicked.connect(lambda: self.run(self.results.currentItem())); layout.addWidget(run)
        self.refresh(); self.query.setFocus()

    def refresh(self):
        self.results.clear(); term = self.query.text().strip().casefold(); seen = set()
        for label, target in self.service.commands():
            if term and term not in label.casefold(): continue
            if label in seen: continue
            seen.add(label); item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, target)
            if not target.isEnabled():
                item.setText(label + ' — unavailable (check prerequisites)'); item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            self.results.addItem(item)
        for article in search(term, self.service.module):
            item = QListWidgetItem('Help: ' + article.title); item.setData(Qt.ItemDataRole.UserRole, article.id); self.results.addItem(item)
        if self.results.count(): self.results.setCurrentRow(0)

    def run(self, item):
        if item is None or not item.flags() & Qt.ItemFlag.ItemIsEnabled: return
        target = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(target, str): self.close(); self.service.open_help(target); return
        try:
            if not target.isEnabled(): self.refresh(); return
            self.close()
            if isinstance(target, QAction): target.trigger()
            elif isinstance(target, QAbstractButton): target.click()
        except RuntimeError: self.notice.setText('That command is no longer available. Reopen the palette.')


class TaskChooser(QDialog):
    def __init__(self, service):
        super().__init__(service.hub); self.service = service; self.setWindowTitle('Guided Tasks — ' + NAMES[service.module]); self.resize(620, 440)
        layout = QVBoxLayout(self)
        self.mode = QComboBox(); self.mode.addItems(['Choose data mode…', 'Isolated practice (synthetic data)', 'My collection (current configured catalog)']); layout.addWidget(self.mode)
        label = QLabel('Practice opens a separate application with independent settings and catalogs. My collection uses your current profile; normal save, import and file-operation confirmations still apply.'); label.setWordWrap(True); layout.addWidget(label)
        self.choices = tasks(service.module); self.listing = QListWidget()
        for title, _, _ in self.choices: self.listing.addItem(title)
        self.listing.setCurrentRow(0); layout.addWidget(self.listing)
        self.explanation = QLabel(); self.explanation.setWordWrap(True); layout.addWidget(self.explanation)
        self.listing.currentRowChanged.connect(self.describe)
        self.start = QPushButton('Start selected task'); self.start.setEnabled(False); self.start.clicked.connect(self.begin); layout.addWidget(self.start)
        self.mode.currentIndexChanged.connect(lambda index: self.start.setEnabled(index > 0))
        self.describe(0)
        samples = service.hub.state.get('practice_files')
        if samples:
            practice = QLabel('SYNTHETIC PRACTICE. Sample import files: ' + samples); practice.setWordWrap(True); layout.addWidget(practice)

    def describe(self, index):
        if 0 <= index < len(self.choices): self.explanation.setText(self.choices[index][2])

    def begin(self):
        index = self.listing.currentRow()
        if index < 0 or self.mode.currentIndex() == 0: return
        if self.mode.currentIndex() == 1:
            self.close(); self.service.practice(task=self.choices[index][0]); return
        title, steps, verification = self.choices[index]
        self.close(); self.service.start_tour(steps + ('verify',), True, title, verification)


SYMPTOMS = {
    'I cannot find an item': ('Is a search or filter active?',
        'Clear filters, including discovery selected-items filters, then check the profile, module and Trash. No matching results differs from an empty catalog.',
        'If all filters are clear, check that the correct catalog is selected and accessible. Avoid creating a duplicate record before checking Trash.', 'guide'),
    'An action is greyed out': ('Is a writable catalog configured and an appropriate item selected?',
        'Check active operations, Trash, checked-item versus highlighted-item selection, and runtime compatibility. The command palette preserves these guards.',
        'Open Settings → Preferences to inspect the catalog. Configure it and select the required item before retrying.', 'settings'),
    'A linked file will not open': ('Has its drive or original location moved or disconnected?',
        'Reconnect the drive and check file access. If offered by the module, use Locate linked file and verify the replacement. Changing metadata alone does not recover missing bytes.',
        'Check permissions and the configured reader/player. Keep the catalog while diagnosing; do not delete recovery data.', 'guide'),
    'An import or document job failed': ('Did part of the operation succeed?',
        'Read the operation summary and job errors. Review partial success before retrying; do not assume a whole batch was rolled back.',
        'Review input format, duplicate warnings, write permissions and required external dependencies. Activity and recovery retains interrupted work when supported.', 'guide'),
    'My edit did not save': ('Does the editor still contain your changes?',
        'Keep the editor open and inspect its validation or error. Retry only after resolving the cause; preservation does not mean a catalog save succeeded.',
        'Review Activity and recovery for preserved or interrupted work. Keep settings and recovery data and prepare a report with reproduction steps.', 'report'),
    'The Docker tester will not start': ('Is Docker running and accessible to your normal user?',
        'Run python3 tester.py status and inspect logs. If the browser port is busy, start with --port 6081. Save documents before stopping the tester.',
        'Ask the machine administrator to configure Docker. Copy the whole kit to a writable local folder and verify SHA256SUMS. An image archive does not include your test-data backup.', 'installation'),
}


class Troubleshooter(QDialog):
    def __init__(self, service):
        super().__init__(service.hub); self.service = service; self.setWindowTitle('Troubleshooting'); self.resize(640, 440)
        layout = QVBoxLayout(self); self.symptom = QComboBox(); self.symptom.addItems(SYMPTOMS); layout.addWidget(self.symptom)
        self.question = QLabel(); self.question.setWordWrap(True); layout.addWidget(self.question)
        row = QHBoxLayout(); layout.addLayout(row)
        for label, answer in (('Yes', True), ('No / unsure', False)):
            button = QPushButton(label); button.clicked.connect(lambda checked=False, a=answer: self.answer(a)); row.addWidget(button)
        self.result = QLabel(); self.result.setWordWrap(True); layout.addWidget(self.result, 1)
        self.related = QPushButton('Open related help / tool'); self.related.clicked.connect(self.open_related); layout.addWidget(self.related)
        report = QPushButton('Report Problem'); report.clicked.connect(service.report_problem); layout.addWidget(report)
        self.symptom.currentIndexChanged.connect(self.reset); self.reset()

    def reset(self, *_):
        self.question.setText(SYMPTOMS[self.symptom.currentText()][0]); self.result.setText('Choose an answer to see the next checks. No repairs run automatically.'); self.related.setEnabled(False)

    def answer(self, yes):
        self.result.setText(SYMPTOMS[self.symptom.currentText()][1 if yes else 2]); self.related.setEnabled(True)

    def open_related(self):
        destination = SYMPTOMS[self.symptom.currentText()][3]
        if destination == 'settings': self.service.hub.show_appearance()
        elif destination == 'report': self.service.report_problem()
        else: self.service.open_help('Installation and upgrades' if destination == 'installation' else 'guide:' + self.service.module)


class Assistance(QObject):
    def __init__(self, hub, menu):
        super().__init__(hub); self.hub = hub; self.dialogs = []; self.tour = None; self.welcome = None
        self.practice_process = None; self.shown_auto = set(); self.empty_panels = {}; self.actions = {}
        menu.clear()
        for label, callback in (
            ('Getting Started', self.onboarding), ('Feature Tour', self.feature_tour),
            ('Guided Tasks', self.guided_tasks), ('User guide', lambda: self.open_help('guide:' + self.module)),
            ('Search Help', self.search_help), ('Troubleshooting', self.troubleshooting),
            ('Learning center', lambda: self.open_help('learning')), ('Keyboard Shortcuts', lambda: self.open_help('reference')),
            ('Command palette', self.palette), ('Occasional tips', self.toggle_tips),
            ('Release Notes', lambda: self.open_help('release-notes')), ('Report Problem', self.report_problem),
            ('Installation and upgrades', lambda: self.open_help('Installation and upgrades'))):
            action = menu.addAction(label); action.triggered.connect(lambda checked=False, fn=callback: fn()); self.actions[label] = action
        if hasattr(hub, 'show_diagnostics'):
            menu.addAction('Preview redacted diagnostics…').triggered.connect(hub.show_diagnostics)
        from .help_ui import about_name, about_text
        module = getattr(hub, 'host_module', None)
        menu.addAction('About ' + about_name(module)).triggered.connect(lambda: QMessageBox.about(hub, 'About ' + about_name(module), about_text(module)))
        for label, shortcut in (('User guide', 'F1'), ('Search Help', 'Ctrl+Shift+H'), ('Command palette', 'Ctrl+Shift+P')):
            self.actions[label].setShortcut(QKeySequence(shortcut))
        self.search_action = QAction('Focus collection search', hub); self.search_action.setShortcut('Ctrl+F')
        self.search_action.triggered.connect(self.focus_search); hub.addAction(self.search_action)
        self.tip_box = QWidget(hub); tip_layout = QHBoxLayout(self.tip_box); tip_layout.setContentsMargins(4, 4, 4, 4)
        self.tip_text = QLabel(); self.tip_text.setWordWrap(True); tip_layout.addWidget(self.tip_text, 1)
        for label, callback in (('Learn more', lambda: self.open_help('reference')), ('Dismiss', self.tip_box.hide), ('Turn tips off', self.disable_tips)):
            button = QPushButton(label); button.clicked.connect(callback); tip_layout.addWidget(button)
        hub.centralWidget().layout().addWidget(self.tip_box); self.tip_box.hide()
        QApplication.instance().installEventFilter(self)
        self.timer = QTimer(self); self.timer.setInterval(700); self.timer.timeout.connect(self.refresh); self.timer.start()
        self.last_module = None
        self.settings_control = next((b for b in hub.findChildren(QAbstractButton) if b.text() == 'Settings…'), None)

    @property
    def module(self): return active_module(self.hub)

    def preferences(self, module=None): return Preferences(self.hub.app_data, self.hub.state['profile_id'], module or self.module)

    def save_preferences(self, module=None, **values):
        try: self.preferences(module).update(**values); return True
        except (OSError, ValueError):
            self.hub.statusBar().showMessage('Assistance preferences could not be saved. Help remains available.'); return False

    def show(self, dialog):
        self.dialogs.append(dialog)
        dialog.finished.connect(lambda: self.dialogs.remove(dialog) if dialog in self.dialogs else None)
        dialog.finished.connect(dialog.deleteLater); dialog.show(); dialog.raise_(); return dialog

    def open_help(self, ident=None):
        module = self.module; dialog = getattr(self.hub, 'help_dialog', None)
        if not isinstance(dialog, HelpCenter) or dialog.module != module:
            if dialog: dialog.close()
            dialog = HelpCenter(self); self.hub.help_dialog = dialog
        if ident: dialog.open_id(ident)
        dialog.show(); dialog.raise_(); dialog.activateWindow(); return dialog

    def search_help(self):
        dialog = self.open_help(); dialog.global_search.setFocus()

    def onboarding(self, module=None):
        if self.welcome and self.welcome.isVisible(): self.welcome.raise_(); return
        self.welcome = WelcomeDialog(self, module); self.show(self.welcome)
        self.welcome.finished.connect(lambda: setattr(self, 'welcome', None))

    def feature_tour(self):
        keys = tuple(bindings(self.hub, self.module))
        self.start_tour(keys, False)

    def start_tour(self, steps, interactive=False, title='Feature Tour', completion=''):
        if not steps:
            self.open_help('getting-started'); return
        if self.tour: self.tour.reject()
        self.tour = TourDialog(self, steps, interactive, title, completion); self.show(self.tour)
        self.tour.finished.connect(lambda: setattr(self, 'tour', None))

    def guided_tasks(self): self.show(TaskChooser(self))
    def troubleshooting(self): self.show(Troubleshooter(self))
    def report_problem(self): self.show(ReportDialog(self))
    def palette(self): self.show(PaletteDialog(self))

    def focus_search(self):
        target = bindings(self.hub, self.module).get('search')
        if isinstance(target, QWidget): target.setFocus(); target.selectAll()

    def commands(self):
        result = []
        # Menu traversal excludes hidden modules and uses the actions' existing guards.
        def walk(menu, prefix):
            for action in menu.actions():
                if action.isSeparator() or not action.isVisible(): continue
                if action.menu(): walk(action.menu(), prefix + action.text().replace('&', '') + ' → ')
                else: result.append((prefix + action.text().replace('&', ''), action))
        for action in self.hub.menuBar().actions():
            if action.menu() and action.isVisible(): walk(action.menu(), '')
        for key, obj in bindings(self.hub, self.module).items():
            if isinstance(obj, QAbstractButton):
                label = obj.text().replace('&', '')
                if label: result.append((('Modules → ' if key.startswith('launch:') else 'Current module → ') + label, obj))
        return result

    def owned(self, widget):
        while isinstance(widget, QWidget):
            if widget is self.hub: return True
            widget = widget.parentWidget()
        return False

    def eventFilter(self, obj, event):
        if not isinstance(obj, QWidget): return False
        if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_F1 and self.owned(obj):
            self.context_help(obj); return True
        if event.type() == QEvent.Type.Show and self.owned(obj):
            if isinstance(obj, QDialog) and not obj.property('assistance_internal') and obj not in self.dialogs and obj is not getattr(self.hub, 'help_dialog', None):
                if obj.layout() and not obj.property('context_help_installed') and not isinstance(obj, QMessageBox):
                    obj.setProperty('context_help_installed', True)
                    button = QPushButton('Help for this screen (F1)', obj); button.setAccessibleName('Help for this screen')
                    button.clicked.connect(lambda checked=False, w=obj: self.context_help(w)); obj.layout().addWidget(button)
            self.annotate(obj)
        return False

    def annotate(self, root):
        # Keep explicit module tooltips; derive missing field descriptions from labels.
        for field in root.findChildren(QWidget):
            if not isinstance(field, (QLineEdit, QComboBox)) or field.toolTip(): continue
            label = field.accessibleName() or (field.placeholderText() if isinstance(field, QLineEdit) else '')
            parent = field.parentWidget(); form = parent.layout() if parent else None
            if isinstance(form, QFormLayout):
                caption = form.labelForField(field)
                if isinstance(caption, QLabel): label = caption.text().replace('&', '')
            if label:
                field.setToolTip(label + '. Press F1 for this screen’s requirements and workflow.')
                if not field.accessibleName(): field.setAccessibleName(label)

    def context_help(self, widget=None):
        widget = widget or QApplication.focusWidget(); title = widget.window().windowTitle() if isinstance(widget, QWidget) else NAMES[self.module]
        low = title.casefold()
        key = 'troubleshooting' if any(t in low for t in ('error', 'fail', 'recover')) else 'tasks' if any(t in low for t in ('import', 'export', 'edit', 'process', 'report')) else 'reference' if any(t in low for t in ('setting', 'preference')) else 'getting-started'
        article = next(a for a in articles() if a.id == key)
        from .help_ui import read_topic
        import re
        guide = read_topic('User guide', self.module)
        terms = ('import', 'export', 'metadata', 'report', 'setting', 'search', 'related', 'bibliograph', 'office', 'pdf', 'organiz')
        relevant = [section for section in re.split(r'\n(?=## )', guide)
                    if any(term in low and term in section.casefold() for term in terms)]
        detail = '\n\n'.join(relevant[:3]) if relevant else guide
        body = '# Help for this screen\n\n' + title + '\n\n' + article.body + '\n\n# ' + NAMES[self.module] + ' workflow details\n\n' + detail
        self.open_help().display(Article('context', 'Help for this screen', body, self.module))

    def refresh(self):
        if not self.hub.isVisible() or getattr(self.hub, 'closing', False): return
        module = self.module
        if module != self.last_module:
            self.last_module = module; self.tip_box.hide()
            if self.tour and self.tour.module != module: self.tour.reject()
        self.refresh_empty(module)
        for key, target in bindings(self.hub, module).items():
            title, description = CONTROL_TEXT.get(key, ('Open module', 'Open or focus this collection module.'))
            if not target.objectName(): target.setObjectName('assistance_' + module + '_' + key.replace(':', '_'))
            if not target.property('assistance_bound_tip'):
                existing = target.toolTip()
                target.setToolTip((existing + '\n' if existing and description not in existing else '') + description)
                target.setProperty('assistance_bound_tip', True)
            if isinstance(target, QWidget) and not target.accessibleName(): target.setAccessibleName(title)
        import os
        practice_task = os.environ.get('MEDIAINATOR_PRACTICE_TASK')
        if practice_task and os.environ.get('MEDIAINATOR_PRACTICE_MODULE') == module and not getattr(self, 'practice_task_started', False):
            choice = next((t for t in tasks(module) if t[0] == practice_task), None)
            if choice:
                self.practice_task_started = True
                self.start_tour(choice[1] + ('verify',), True, choice[0] + ' — SYNTHETIC PRACTICE', choice[2]); return
        if os.environ.get('MEDIAINATOR_DISABLE_ONBOARDING') == '1': return
        if QApplication.activeModalWidget() or self.dialogs: return
        if not getattr(self.hub, 'host_module', None) and 'hub' not in self.shown_auto:
            try: hub_dismissed = self.preferences('hub').read().get('onboarding_dismissed')
            except ValueError: hub_dismissed = True
            if not hub_dismissed:
                self.shown_auto.add('hub'); self.onboarding('hub'); return
        if module in self.shown_auto: return
        try: saved = self.preferences().read()
        except ValueError: return
        if not saved.get('onboarding_dismissed'):
            self.shown_auto.add(module); self.onboarding()
        elif self.preferences().tip_due():
            tips = ('Ctrl+Shift+P searches available commands without bypassing their prerequisites.',
                    'Guided Tasks offers isolated synthetic practice, separate from your collection.',
                    'A workspace remembers layout and selections; it is not a backup of your files.')
            index = int(saved.get('tip_index', 0)) % len(tips)
            self.tip_text.setText('Did you know? ' + tips[index]); self.tip_box.show()
            self.save_preferences(last_tip=time.time(), tip_index=index + 1); self.shown_auto.add(module)

    def toggle_tips(self):
        try: enabled = self.preferences().read().get('tips_enabled', True)
        except ValueError: enabled = True
        dialog = QDialog(self.hub); dialog.setWindowTitle('Occasional tips'); layout = QVBoxLayout(dialog)
        box = QCheckBox('Show occasional tips (at most once per seven days for this module/profile)'); box.setChecked(enabled); layout.addWidget(box)
        save = QPushButton('Save'); save.clicked.connect(lambda: (self.save_preferences(tips_enabled=box.isChecked()), self.tip_box.hide(), dialog.accept())); layout.addWidget(save)
        self.show(dialog)

    def disable_tips(self): self.save_preferences(tips_enabled=False); self.tip_box.hide()

    def refresh_empty(self, module):
        panel = getattr(self.hub, module, None)
        if module == 'hub' or panel is None: return
        if module not in self.empty_panels or self.empty_panels[module][0] is not panel:
            box = QWidget(panel); layout = QVBoxLayout(box); message = QLabel(); message.setWordWrap(True); layout.addWidget(message)
            row = QHBoxLayout(); layout.addLayout(row)
            primary = QPushButton(); row.addWidget(primary)
            practice = QPushButton('Try isolated practice…'); practice.clicked.connect(self.practice); row.addWidget(practice)
            learn = QPushButton('Learn more'); learn.clicked.connect(lambda: self.open_help('guide:' + self.module)); row.addWidget(learn)
            panel.layout().insertWidget(1, box); self.empty_panels[module] = (panel, box, message, primary)
            primary.clicked.connect(lambda checked=False, m=module: self.empty_action(m))
        _, box, message, primary = self.empty_panels[module]
        if module == 'documentinator':
            total = panel.inputs.count(); visible = total
        else:
            items = getattr(panel, 'items', getattr(panel, 'books', getattr(panel, 'movies', getattr(panel, 'albums', ()))))
            if module == 'paperinator': items = getattr(getattr(panel, 'library', None), 'items', ())
            total = len(items); visible = len(getattr(panel, 'visible', items))
        error = getattr(panel, 'load_error', '')
        trash = getattr(panel, 'trash_view', getattr(getattr(panel, 'item_actions', None), 'trash_view', None))
        in_trash = bool(trash and trash.isChecked())
        show = bool(error) or not total or not visible
        box.setVisible(show)
        if error:
            message.setText('Catalog unavailable. Check its selected location, drive access and permissions. This is not an empty collection.'); primary.setText('Review settings…')
        elif in_trash:
            message.setText('No matching items in Trash. Return to the collection or clear filters.'); primary.setText('Return to collection')
        elif total and not visible:
            message.setText('No items match the current filters. Clear filters to see the collection.'); primary.setText('Clear filters')
        else:
            message.setText('No input files yet. Add files, select an operation and review output settings.' if module == 'documentinator' else 'No records yet. Configure a catalog and add your first item, or explore isolated synthetic practice.')
            primary.setText('Get started…')

    def empty_action(self, module):
        panel = getattr(self.hub, module, None)
        if panel is None: return
        if getattr(panel, 'load_error', ''): self.hub.show_appearance(); return
        trash = getattr(panel, 'trash_view', getattr(getattr(panel, 'item_actions', None), 'trash_view', None))
        if trash and trash.isChecked(): trash.setChecked(False); return
        key = 'references' if module == 'organizeinator' else 'add'
        primary = self.empty_panels[module][3]
        if primary.text() == 'Clear filters':
            clear = getattr(panel, 'clear_filters', getattr(panel, 'clear_search_filters', None))
            if clear: clear()
            return
        target = bindings(self.hub, module).get(key)
        if target and target.isEnabled():
            if isinstance(target, QAction): target.trigger()
            elif isinstance(target, QAbstractButton): target.click()
        else: self.hub.show_appearance()

    def shutdown(self):
        self.timer.stop()
        for dialog in list(self.dialogs): dialog.close()
        self.tip_box.hide()
        QApplication.instance().removeEventFilter(self)

    def practice(self, task=None):
        from PyQt6.QtCore import QProcess, QProcessEnvironment
        import sys
        process = QProcess(self); self.practice_process = process
        process.setProgram(sys.executable); process.setArguments(['-m', 'mediainator.assistance_practice', '--module', self.module, '--root', str(self.hub.app_data / 'Practice')])
        env = QProcessEnvironment.systemEnvironment(); env.remove('MEDIAINATOR_SAMPLE_LAB')
        if task: env.insert('MEDIAINATOR_PRACTICE_TASK', task)
        env.insert('MEDIAINATOR_PRACTICE_MODULE', self.module)
        process.setProcessEnvironment(env)
        process.setWorkingDirectory(str(Path(__file__).resolve().parent.parent))
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        log = self.hub.app_data / 'Practice' / 'launcher.log'; log.parent.mkdir(parents=True, exist_ok=True)
        process.setStandardOutputFile(str(log))
        started, pid = process.startDetached()
        if not started:
            QMessageBox.warning(self.hub, 'Practice could not start', 'The separate practice application could not start. Your real collection was not changed.')
            return
        self.practice_pid = pid
        self.hub.statusBar().showMessage('Preparing a separate synthetic practice application. Your current catalogs stay in this window.')


def install(hub, menu):
    hub.assistance = Assistance(hub, menu)
    return hub.assistance
