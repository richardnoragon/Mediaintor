import tempfile,json,time,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QWidget
from mediainator.reports import ReportPreferences
from mediainator.report_ui import ReportDialog
APP=QApplication.instance() or QApplication([])
class CatalogExportTests(unittest.TestCase):
    def test_slots_isolated(self):
        with tempfile.TemporaryDirectory() as root:
            exports=ReportPreferences(root,'user','export')
            for slot in range(1,6):exports.save('gameinator',slot,str(slot),dict(fields=['title'],scope='view'),slot==2)
            with self.assertRaises(ValueError):exports.save('gameinator',6,'six',dict(fields=['title']))
            self.assertEqual(len(exports.load('gameinator')),5)
            self.assertTrue(exports.load('gameinator')[2]['default'])
            self.assertEqual(exports.load('movieinator'),{})
            self.assertEqual(ReportPreferences(root,'other','export').load('gameinator'),{})
            self.assertEqual(ReportPreferences(root,'user').load('gameinator'),{})
    def test_settings_first_field_scope_export_and_default(self):
        with tempfile.TemporaryDirectory() as root:
            hub=NS(store=NS(path=Path(root)/'settings.json'),state={'profile_id':'one'})
            panel=QWidget();records={'1':dict(title='Chosen',notes='secret',attachments=[dict(path='/private/a.pdf')]),'2':dict(title='Other')}
            with patch('mediainator.report_ui.snapshot',return_value=(records,dict(selected=['1'],view=['1'],all=['1','2']))), patch('mediainator.report_ui.QFileDialog.getSaveFileName',return_value=(str(Path(root)/'out.json'),'')) as picker:
                dialog=ReportDialog(panel,'gameinator',hub,export=True)
                picker.assert_not_called()
                dialog.apply(dict(fields=['title','attachments'],scope='view',sort='title',paths=False))
                dialog.name.setText('Filtered');dialog.default.setChecked(True);dialog.save_slot()
                dialog.generate()
                deadline=time.time()+5
                while dialog.worker and time.time()<deadline:APP.processEvents();time.sleep(.01)
                payload=json.loads((Path(root)/'out.json').read_text())
                self.assertEqual(payload['items'],[dict(title='Chosen',attachments=[dict(path='a.pdf')])])
                dialog.close()
                reopened=ReportDialog(panel,'gameinator',hub,export=True)
                self.assertEqual(reopened.values()['scope'],'view');self.assertEqual(set(reopened.values()['fields']),{'title','attachments'});reopened.close()
