"""Add five organizer scenarios to a fresh lab, or an idle registered lab and baseline."""
from pathlib import Path
import sys,json,zipfile,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mediainator.organize_library import IntakeIndex
from mediainator.sample_lab import files,configuration


def extend(root,reference_root=None):
    root=Path(root);reference_root=Path(reference_root or root)
    target=root/'organize-interactions'
    if target.exists():raise ValueError('Organizer fixtures already exist; refusing to overwrite.')
    target.mkdir()
    for i in range(1,6):
        case=target/'sources'/f'Case {i}';case.mkdir(parents=True)
        text=f'Organizer example {i}. Original content must survive organization and undo.\n'
        (case/'Notes.txt').write_text(text);(case/'Duplicate notes.txt').write_text(text)
        (case/'Data.csv').write_text(f'case,value\n{i},{i*10}\n')
        with zipfile.ZipFile(case/'Archive.zip','w') as z:z.writestr('Notes.txt',text)
    profile=json.loads((root/'lab.json').read_text())['profile_id']
    index=IntakeIndex(root/'databases/Collections/organizeinator/profiles'/profile/'catalog.sqlite')
    index.scan(target/'sources')
    for i in range(1,6):
        rows=[r for r in index.files() if str(target/'sources'/f'Case {i}')+'/' in r['path']]
        ids=[r['id'] for r in rows]
        for kind in ('Collection','Project','Topic'):index.assign(ids,index.group(kind,f'Organizer example {i}'))
        index.annotate(ids,f'sample, case-{i}',f'Five-case organization example {i}')
        index.rule(f'Case {i}/*.txt',f'Reviewed/Case {i}',10)
    if reference_root!=root:
        for row in index.files():
            path=Path(row['path'])
            if path.is_relative_to(target):index.relocate(path,reference_root/path.relative_to(root))
    (target/'README.txt').write_text(
        'Five organizer cases: each contains two exact duplicate text files, CSV and ZIP.\n'
        'Tools > File references / collections: search case-1 through case-5; filter each Collection, Project and Topic; edit tags/notes, assign/remove groups, forget references (originals remain).\n'
        'Tools > Find exact duplicates: expect five pairs before changing files.\n'
        'Tools > Organization rules: five editable rules route text files to Reviewed/Case N.\n'
        'Tools > Analyze / organize folders: choose organize-interactions/sources and a separate output folder. CSV is left for manual destination review; review each destination and override if desired.\n'
        'Test Copy, Move, Link separately with Undo between runs. Move updates indexed paths; Undo restores them. Reports/export describe batch history. Never select managed database/library folders.\n')


if __name__=='__main__':
    import argparse,fcntl
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);args=parser.parse_args()
    root,_=configuration(args.root);baseline=root.with_name(root.name+'.baseline')
    with root.with_name(root.name+'.users.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest=baseline/'.baseline-hashes.json'
        expected=json.loads(manifest.read_text());actual=files(baseline);actual.pop(manifest.name,None)
        if expected!=actual:raise ValueError('Baseline integrity check failed.')
        if any((p/'organize-interactions').exists() for p in (root,baseline)):raise ValueError('Fixtures already exist.')
        # Preserve database copies before adding only reference tables and examples.
        for p in (root,baseline):
            profile=json.loads((p/'lab.json').read_text())['profile_id']
            db=p/'databases/Collections/organizeinator/profiles'/profile/'catalog.sqlite'
            shutil.copy2(db,db.with_name('before-foundation.sqlite'))
            extend(p,root)
        hashes=files(baseline);hashes.pop(manifest.name,None)
        temporary=manifest.with_suffix('.tmp');temporary.write_text(json.dumps(hashes,sort_keys=True));temporary.replace(manifest)
        print('Added five organizer cases; existing lab data preserved; reset baseline verified and extended.')
