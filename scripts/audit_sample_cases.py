"""Read-only minimum fixture counts for the prepared five-case lab."""
import json,sqlite3,sys
from pathlib import Path
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mediainator.modules import MODULES
from mediainator.collection_specs import SPECS
from mediainator.collection_store import CollectionStore
from mediainator.movie_store import MovieStore
from mediainator.music_store import MusicStore
from mediainator.paper_store import PaperStore

def audit(root):
    root=Path(root);profile=json.loads((root/'lab.json').read_text())['profile_id'];counts={}
    for module in MODULES:
        for group in ('imports','exports','reports'):
            for i in range(1,6):assert (root/group/module.id/f'Case {i}').is_dir(),(module.id,group,i)
        for i in range(1,6):assert any((root/'imports'/module.id/f'Case {i}').iterdir())
    for mid in SPECS:
        store=CollectionStore(root/'databases/Collections'/mid/'profiles'/profile,mid,profile)
        items=store.load();assert len(items)>=5,(mid,len(items));counts[mid]=len(items)
        if mid!='organizeinator':
            assert len(store.load(True))>=5
            assert sum(len(item.files)>=5 for item in items)>=5
    for mid,cls,path in [('movieinator',MovieStore,'Movies/catalog.sqlite'),('musicinator',MusicStore,'Music/catalog.sqlite')]:
        items=cls(root/'databases'/path,profile).load();assert len(items)>=5;counts[mid]=len(items)
        for item in items:
            assert len(item.editions)>=5
            assert sum(len(edition.copies)>=5 for edition in item.editions)>=5
    papers=PaperStore(root/'databases/Paper/profiles'/profile,profile).load()
    assert len(papers.items)>=5;counts['paperinator']=len(papers.items)
    for item in papers.items:
        assert len(item.versions)>=5
        for version in item.versions:assert len(version.files)>=5
    cfg=root/'profile/config/Media-inator/Media-inator'
    with closing(sqlite3.connect(cfg/'Reports.sqlite')) as db:
        for module in MODULES:assert db.execute('SELECT count(*) FROM report_preferences WHERE module_id=?',(module.id,)).fetchone()[0]==5
    with closing(sqlite3.connect(root/'databases/Calibre/metadata.db')) as db:
        counts['bookinator']=db.execute('SELECT count(*) FROM books').fetchone()[0];assert counts['bookinator']>=5
    assert len(json.loads((cfg/'workspaces.json').read_text())['named'])==5
    if (root/'interaction-cases.json').exists():
        from mediainator.document_core import DocumentJobs,OPERATIONS
        from hashlib import sha256
        interactions=json.loads((root/'interaction-cases.json').read_text())
        assert all(len(entry['cases'])>=5 for entry in interactions)
        rows=DocumentJobs(root/'databases/Collections/documentinator/profiles'/profile/'DocumentJobs.sqlite').rows()
        for operation in OPERATIONS:
            assert sum(row['status']=='Success' and row['spec']['operation']==operation for row in rows)>=5,operation
        assert sum(row['status']=='Failed' for row in rows)>=5
        for row in rows:
            for path in row['spec']['inputs']:assert Path(path).is_file(),path
            if row['status']=='Success':
                assert row['outputs']
                for path in row['outputs']:assert Path(path).is_file() and Path(path).stat().st_size,path
        with closing(sqlite3.connect(cfg/'CatalogExports.sqlite')) as db:
            for module in MODULES:assert db.execute('SELECT count(*) FROM report_preferences WHERE module_id=?',(module.id,)).fetchone()[0]==5
        # Operation input copies must still match the untouched fixture masters.
        for operation in OPERATIONS:
            for i in range(1,6):
                master=root/'document-interactions/sources'/f'Case {i}'
                case=root/'document-interactions'/operation/f'Case {i}'
                for path in master.iterdir():assert sha256(path.read_bytes()).digest()==sha256((case/path.name).read_bytes()).digest(),str(case/path.name)
        counts['documentinator_jobs']=len(rows)
    cases=json.loads((root/'dialog-test-cases.json').read_text());assert cases and all(len(c['cases'])>=5 for c in cases)
    return dict(modules=counts,dialogs=len(cases),scenarios=sum(len(c['cases']) for c in cases))

if __name__=='__main__':print(json.dumps(audit(sys.argv[1]),indent=2))
