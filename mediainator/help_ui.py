"""Offline application help. Opening help never probes Calibre or user data."""
from pathlib import Path
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QComboBox,QTextBrowser,QLineEdit,QPushButton,QLabel,QMessageBox,QApplication
from . import __version__
from .guide_paths import GUIDES
from urllib.parse import unquote
from PyQt6.QtCore import QUrl

TOPICS = {'User guide':'USER_GUIDE.md','Installation and upgrades':'INSTALL.md','Troubleshooting':'TROUBLESHOOTING.md'}

def documentation_root():
    root=Path(__file__).resolve().parent.parent
    return root/'packaging' if (root/'packaging').is_dir() else root

def guide_path(module='hub'):
    return Path(__file__).resolve().parent.parent/GUIDES.get(module,GUIDES['hub'])

def read_topic(topic,module='hub'):
    try:return (guide_path(module) if topic=='User guide' else documentation_root()/TOPICS[topic]).read_text(encoding='utf-8')
    except OSError:
        return '# Help file unavailable\n\nThe installed help file is missing or unreadable. Reinstall the same trusted bundle after closing Media-inator. Keep your settings and recovery data. Library operations are not needed to read help.'

class HelpDialog(QDialog):
    def __init__(self,parent=None,topic='User guide',module='hub'):
        super().__init__(parent);self.module=module;self.visited=set();self.current_path=None;self.setWindowTitle('Media-inator Help');self.resize(820,640)
        layout=QVBoxLayout(self)
        self.topics=QComboBox();self.topics.addItems(TOPICS);self.topics.setAccessibleName('Help topic');layout.addWidget(self.topics)
        bar=QHBoxLayout();self.search=QLineEdit();self.search.setPlaceholderText('Find in this topic');self.search.setAccessibleName('Find in help');bar.addWidget(self.search)
        next_button=QPushButton('Find next');next_button.clicked.connect(self.find_next);self.search.returnPressed.connect(self.find_next);bar.addWidget(next_button);layout.addLayout(bar)
        self.browser=QTextBrowser();self.browser.setOpenLinks(False);self.browser.setOpenExternalLinks(False);layout.addWidget(self.browser)
        self.browser.anchorClicked.connect(self.follow_link)
        self.notice=QLabel();layout.addWidget(self.notice)
        contact=QPushButton('Contact developer');contact.clicked.connect(self.contact_developer);layout.addWidget(contact)
        close=QPushButton('Close help');close.clicked.connect(self.close);layout.addWidget(close)
        self.topics.currentTextChanged.connect(self.show_topic);self.topics.setCurrentText(topic);self.show_topic(topic)
    def show_topic(self,topic):
        self.current_path=(guide_path(self.module) if topic=='User guide' else documentation_root()/TOPICS[topic]).resolve()
        self.visited.add(self.current_path)
        self.browser.setMarkdown(read_topic(topic,self.module));self.notice.setText('Offline help — no library data is accessed.')
    def follow_link(self,url):
        if url.toString().startswith('#'):
            self.browser.scrollToAnchor(url.fragment());return
        if url.scheme() not in ('','file'):
            self.notice.setText('External links are not opened automatically.');return
        path=Path(unquote(url.path()))
        target=(path if path.is_absolute() else self.current_path.parent/path).resolve()
        allowed={guide_path(key).resolve() for key in GUIDES}
        if target not in allowed:
            self.notice.setText('This link is not an installed module or Hub guide.');return
        if target in self.visited:
            self.notice.setText('You have already accessed this guide in this window. Use Contact developer to report a navigation problem.')
            return
        try:content=target.read_text(encoding='utf-8')
        except OSError:
            self.notice.setText('This guide is unavailable. Use Contact developer to report it.');return
        self.visited.add(target);self.current_path=target
        self.browser.setMarkdown(content)
        self.notice.setText('Offline guide — '+target.parent.name)
        if url.fragment():self.browser.scrollToAnchor(url.fragment())

    def contact_developer(self):
        report=f'Media-inator {__version__} help navigation report\nGuide: {self.current_path.name if self.current_path else "unknown"}\nModule: {self.module}\nProblem: {self.notice.text()}\n\nPlease describe what you expected: '
        box=QMessageBox(self);box.setWindowTitle('Contact developer')
        box.setText('No developer contact address has been configured yet. You can copy a report and share it with the developer through your usual channel. Nothing is sent automatically.')
        copy=box.addButton('Copy report',QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close);box.exec()
        if box.clickedButton()==copy:QApplication.clipboard().setText(report)

    def showEvent(self,event):
        if not self.visited:self.show_topic(self.topics.currentText())
        super().showEvent(event)

    def closeEvent(self,event):
        self.visited.clear();super().closeEvent(event)

    def find_next(self):
        term=self.search.text()
        if not term:return
        if not self.browser.find(term):
            cursor=self.browser.textCursor();cursor.movePosition(cursor.MoveOperation.Start);self.browser.setTextCursor(cursor)
            if not self.browser.find(term):self.notice.setText('Text not found in this topic.');return
        self.notice.setText('Match selected.')

def about_name(module=None):
    from .modules import MODULES
    entry=next((entry for entry in MODULES if entry.id==module),None)
    return entry.name if entry else 'Media-inator Hub'


def about_text(module=None):
    import platform
    from .installation import identity
    from .modules import MODULES
    label,build=identity()
    entry=next((entry for entry in MODULES if entry.id==module),None)
    description=entry.description if entry else 'Launch modules, manage shared preferences and restore workspaces.'
    from PyQt6.QtCore import PYQT_VERSION_STR,qVersion
    calibre='Verified Calibre: 9.2.1, installed separately.\n' if module=='bookinator' else ''
    return (f'{about_name(module)} {__version__} · {label}\n{description}\n\n'
            f'Build: {build}\nPython {platform.python_version()} · PyQt6 {PYQT_VERSION_STR} · Qt {qVersion()}\n\n'
            f'Personal-use preview for Ubuntu 26.04.1 KDE (x86_64).\n{calibre}'
            'Personal-use build. Promotion is separate from milestone acceptance. No release has been published.\n\n'
            'Use Help → User guide for this application’s instructions. Nothing is uploaded.')
