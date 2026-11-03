import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication, QWidget, QMessageBox
from PyQt6.QtCore import QEventLoop, QTimer
from mediainator.default_app_ui import open_item, open_default, missing_default
APP=QApplication.instance() or QApplication([])

class DefaultAppTests(unittest.TestCase):
    def test_missing_default_placeholder(self):
        with patch('mediainator.default_app_ui.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes), patch('mediainator.default_app_ui.QMessageBox.information') as info:
            missing_default(None)
            self.assertIn('DEFAULT-APP-01',info.call_args.args[2])
    def test_each_module_uses_current_file(self):
        for module in ('bookinator','movieinator','musicinator'):
            item=NS(id='one',paths=[('PDF','/a.pdf')],editions=[NS(copies=[NS(path='/a.mp4',files=[NS(path='/a.flac')])])])
            panel=NS(books=[item],state={'selected_book':'one'},current=lambda:item)
            with patch('mediainator.default_app_ui.open_default') as launch:
                open_item(panel,module)
                self.assertEqual(launch.call_args.args[1],{'bookinator':'/a.pdf','movieinator':'/a.mp4','musicinator':'/a.flac'}[module])
    def test_association_present_missing_and_failed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); media=root/'file.txt';media.write_text('example')
            tool=root/'lookup';parent=QWidget()
            for output,code in [('test.desktop',0),('',0),('',1)]:
                tool.write_text('#!/bin/sh\necho '+output+'\nexit '+str(code)+'\n');tool.chmod(0o755)
                with patch('mediainator.default_app_ui.shutil.which',return_value=str(tool)), patch('mediainator.default_app_ui.QDesktopServices.openUrl',return_value=True) as launch, patch('mediainator.default_app_ui.missing_default') as missing, patch('mediainator.default_app_ui.QMessageBox.warning') as warning:
                    open_default(parent,media)
                    loop=QEventLoop();QTimer.singleShot(100,loop.quit);loop.exec()
                    self.assertEqual(launch.called,bool(output))
                    self.assertEqual(missing.called,not output and code==0)
                    self.assertEqual(warning.called,code!=0)
