import tempfile
import unittest
from pathlib import Path
from mediainator.organize_core import analyze, Organizer
from mediainator.organize_library import IntakeIndex, apply_rules, require_unmanaged


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'inbox';self.src.mkdir()
        self.dst=self.root/'output';self.index=IntakeIndex(self.root/'index.sqlite')

    def put(self,name,content=b'example'):
        path=self.src/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(content);return path

    def test_references_membership_search_rescan_and_forget_preserve_files(self):
        path=self.put('one.pdf');self.index.scan(self.src)
        row=self.index.files()[0]
        for kind in ('Collection','Project','Topic'):
            group=self.index.group(kind,'Vacation')
            self.index.assign([row['id']],group)
        self.index.annotate([row['id']],'travel, summer','Memories')
        self.index.scan(self.src)
        self.assertEqual(self.index.files('summer')[0]['id'],row['id'])
        self.assertEqual(len(self.index.files('Vacation')[0]['groups']),3)
        self.index.assign([row['id']],group,remove=True)
        self.assertEqual(self.index.files(group=group),[])
        self.index.forget([row['id']]);self.assertEqual(self.index.files(),[])
        self.assertEqual(path.read_bytes(),b'example')

    def test_duplicate_detection_rechecks_bytes_and_ignores_missing(self):
        a=self.put('a.pdf');b=self.put('b.pdf');self.put('c.pdf',b'different')
        self.index.scan(self.src)
        self.assertEqual(len(self.index.duplicates()),1)
        b.write_bytes(b'changed');self.assertEqual(self.index.duplicates(),[])
        a.unlink();self.assertEqual(self.index.duplicates(),[])

    def test_rules_keep_unrelated_documents_separate(self):
        self.put('invoice.pdf');self.put('letter.pdf')
        self.index.rule('invoice*','Finance',10)
        plan=analyze(self.src,self.dst,rules=self.index.rules())
        paths={Path(r['source']).name:Path(r['target']).parent.name for r in plan}
        self.assertEqual(paths,{'invoice.pdf':'Finance','letter.pdf':'PDFs'})
        self.assertFalse(self.dst.exists())

    def test_companion_rules_priority_conflicts_and_override(self):
        self.put('Film.mkv');self.put('Film.en.srt')
        self.index.rule('*.mkv','Movies',10);self.index.rule('*.srt','Subtitles',10)
        plan=analyze(self.src,self.dst,rules=self.index.rules())
        self.assertTrue(all(r['problem'] for r in plan))
        plan=apply_rules(plan,self.src,self.dst,overrides={plan[0]['source']:'Together'})
        self.assertTrue(all(not r['problem'] for r in plan))
        self.assertTrue(all(Path(r['target']).parent.name=='Together' for r in plan))

    def test_age_disabled_rule_priority_and_traversal(self):
        self.put('new.pdf')
        self.index.rule('*.pdf','TooOld',100,90)
        self.index.rule('*.pdf','Disabled',100,enabled=False)
        self.index.rule('*.pdf','Chosen',10)
        self.index.rule('*','Fallback',1)
        plan=analyze(self.src,self.dst,rules=self.index.rules())
        self.assertEqual(Path(plan[0]['target']).parent.name,'Chosen')
        for folder in ('../outside','/absolute','a/../../b'):
            with self.assertRaises(ValueError):self.index.rule('*',folder)

    def test_managed_libraries_block_scan_preview_execution_and_undo(self):
        self.put('a.pdf');plan=analyze(self.src,self.dst)
        with self.assertRaises(ValueError):self.index.scan(self.src,[self.src])
        with self.assertRaises(ValueError):analyze(self.src,self.dst,protected=[self.dst])
        marker=self.src/'metadata.db';marker.touch()
        with self.assertRaises(ValueError):Organizer(self.index.path).execute(plan)
        marker.unlink()
        journal=Organizer(self.index.path);batch=journal.execute(plan)
        with self.assertRaises(ValueError):journal.undo(batch,[self.dst])
        self.assertTrue(Path(plan[0]['target']).exists())
        journal.undo(batch);self.assertTrue((self.src/'a.pdf').exists())

    def test_exact_rule_ties_block_and_changed_destination_blocks(self):
        self.put('a.pdf');self.index.rule('*.pdf','One',5);self.index.rule('a.*','Two',5)
        plan=analyze(self.src,self.dst,rules=self.index.rules())
        self.assertTrue(plan[0]['problem'])
        plan=apply_rules(plan,self.src,self.dst,overrides={plan[0]['source']:'Reviewed'})
        target=Path(plan[0]['target']);target.parent.mkdir(parents=True);target.write_bytes(b'keep')
        with self.assertRaises(ValueError):Organizer(self.index.path).execute(plan)
        self.assertEqual(target.read_bytes(),b'keep')

    def test_move_reference_and_undo_preserve_annotations(self):
        source=self.put('a.pdf');self.index.scan(self.src)
        ident=self.index.files()[0]['id'];self.index.annotate([ident],'keep','note')
        plan=analyze(self.src,self.dst);journal=Organizer(self.index.path)
        batch=journal.execute(plan);target=Path(plan[0]['target'])
        self.index.relocate(source,target)
        self.assertEqual(self.index.files()[0]['path'],str(target))
        journal.undo(batch);self.index.relocate(target,source)
        self.assertEqual(self.index.files()[0]['tags'],'keep')
        self.assertEqual(self.index.files()[0]['id'],ident)
