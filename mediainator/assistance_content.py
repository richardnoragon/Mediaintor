"""Installed English assistance topics and deterministic offline search."""
from dataclasses import dataclass
from pathlib import Path
import re
from .guide_paths import GUIDES
from .modules import MODULES

ASSETS = Path(__file__).with_name('help_assets')
SHARED = (
    ('getting-started', 'Getting started', 'getting-started.md', 'welcome onboarding first launch create add import demo practice'),
    ('learning', 'Learning center', 'concepts.md', 'why concepts library libraries metadata tags hash hashes duplicate backup recovery'),
    ('tasks', 'Guided tasks', 'tasks.md', 'add create new import export report find search wizard'),
    ('troubleshooting', 'Troubleshooting assistant', 'troubleshooting.md', 'error failed missing empty unavailable repair grey gray disabled problem'),
    ('reference', 'Keyboard shortcuts and reference', 'reference.md', 'keyboard commands palette menus formats settings tips'),
    ('release-notes', 'Release notes', 'release-notes.md', 'changes new updates version release'),
)


@dataclass(frozen=True)
class Article:
    id: str
    title: str
    body: str
    module: str = 'hub'
    keywords: str = ''


def articles():
    from .help_ui import read_topic
    result = []
    for ident, title, file, keywords in SHARED:
        path = ASSETS / file
        if ident == 'release-notes' and (ASSETS.parent.parent / 'CHANGELOG.md').is_file():
            path = ASSETS.parent.parent / 'CHANGELOG.md'
        try: body = path.read_text(encoding='utf-8')
        except OSError: body = '# Help file unavailable\n\nReinstall the trusted bundle; keep settings and recovery data.'
        result.append(Article(ident, title, body, keywords=keywords))
    names = {'hub': 'Media-inator Hub', **{m.id: m.name for m in MODULES}}
    for module in GUIDES:
        result.append(Article('guide:' + module, names[module] + ' user guide', read_topic('User guide', module), module,
                              names[module] + ' add create edit search import export report'))
    for title in ('Installation and upgrades', 'Troubleshooting'):
        result.append(Article(title, title, read_topic(title), keywords='setup install docker upgrade failure recovery'))
    return tuple(result)


ALIASES = {'creating': 'add', 'create': 'add', 'adding': 'add', 'new': 'add',
           'books': 'book', 'coins': 'coin', 'stamps': 'stamp', 'libraries': 'library',
           'errors': 'error', 'grey': 'disabled', 'gray': 'disabled', 'greyed': 'disabled'}


def words(text):
    return [ALIASES.get(w, w) for w in re.findall(r'[a-z0-9]+', text.casefold())]


def search(query, module='hub', catalog=None):
    terms = set(words(query)) - {'a', 'an', 'the', 'how', 'do', 'i', 'to', 'my', 'can', 'is', 'of', 'and'}; found = []
    for article in catalog if catalog is not None else articles():
        title = set(words(article.title)); keys = set(words(article.keywords)); body = set(words(article.body))
        if terms and not terms.issubset(title | keys | body): continue
        score = sum(8 * (t in title) + 4 * (t in keys) + (t in body) for t in terms)
        score += 3 * (article.module == module)
        found.append((score, article))
    return tuple(a for _, a in sorted(found, key=lambda pair: (-pair[0], pair[1].title)))
