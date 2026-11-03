"""Explicit ecosystem registry; unavailable modules never execute launch code."""
from dataclasses import dataclass
from .collection_specs import SPECS

@dataclass(frozen=True)
class ModuleSetting:
    key: str
    label: str
    default: str = ''
    choices: tuple = ()


def view_setting(key):
    return ModuleSetting(key, 'Catalog view', 'Grid', ('Grid', 'List'))


@dataclass(frozen=True)
class Module:
    id: str
    name: str
    description: str
    available: bool = False
    settings: tuple = ()

MODULES = (
    Module("bookinator", "Book-inator", "Browse, read and manage books", True, (view_setting("view"),)),
    Module("musicinator", "Music-inator", "Catalog albums, editions, tracks and owned copies", True, (view_setting("music_view"), ModuleSetting("music_player", "External player command"))),
    Module("movieinator", "Movie-inator", "Catalog movies, editions and owned copies", True, (view_setting("movie_view"), ModuleSetting("movie_player", "External player command"))),
    Module("paperinator", "Paper-inator", "Collect, read, connect and preserve research knowledge", True, (ModuleSetting("paper_startup", "Startup view", "Home Dashboard", ("Home Dashboard", "Library", "Projects", "Restore Last View")), ModuleSetting("paper_reader", "External reader command"))),
    *(Module(s.id, s.name, s.description, True,
             (() if s.id=='documentinator' else (view_setting(s.id + '_view'),)) + ((
                 ModuleSetting('organize_videos', 'Non-TV video folder', 'Movies', ('Movies', 'Home Videos', 'Uncategorized')),
                 ModuleSetting('organize_music', 'Music hierarchy', 'Preserve folders', ('Preserve folders', 'Album')),
                 ModuleSetting('organize_documents', 'Document hierarchy', 'By type', ('By type', 'Flat', 'By name')),
                 ModuleSetting('organize_subtitles', 'Companion matching', 'Language suffixes', ('Language suffixes', 'Exact name')),
             ) if s.id == 'organizeinator' else ()))
      for s in SPECS.values()),
)


def launch_module(module_id, hub):
    module = next((m for m in MODULES if m.id == module_id), None)
    if module is None or not module.available:
        return False
    if hasattr(hub, "processes"):
        return hub.processes.launch(module_id)
    if module.id == "bookinator":
        hub.open_books()
        return True
    if module.id == "musicinator":
        hub.open_music()
        return True
    if module.id == "movieinator":
        hub.open_movies()
        return True
    if module.id == "paperinator":
        hub.open_papers()
        return True
    if module.id in SPECS:
        hub.open_collection(module.id)
        return True
    return False


def module_panel(module_id, hub):
    """Return an open module without launching it."""
    return getattr(hub, module_id, None)


def close_module(module_id, hub):
    """Route module closure through the Hub's existing task/draft/reader review."""
    if not any(m.id == module_id for m in MODULES):
        return False
    if hasattr(hub, "processes"):
        hub.processes.close(module_id)
        return True
    panel = module_panel(module_id, hub)
    if panel is None:
        return True
    hub.close_tab(hub.tabs.indexOf(panel))
    return module_panel(module_id, hub) is None
