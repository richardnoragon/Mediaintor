import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from mediainator.metadata_connection import probe
from mediainator.online_metadata import Preferences, SESSION_KEYS, BUILTINS
from mediainator.online_metadata_ui import SettingsDialog

APP=QApplication.instance() or QApplication([])

class ConnectionTests(unittest.TestCase):
    def test_credentials_checked_without_request(self):
        with patch('mediainator.coin_metadata.Numista.get') as get:
            self.assertIn('required',probe('coininator','coin'))
            self.assertIn('invalid',probe('coininator','coin','bad key'))
            get.assert_not_called()

    def test_provider_credentials_and_secret_errors(self):
        with patch('mediainator.book_metadata_download.search',return_value=[]) as search:
            self.assertIn('accepted',probe('bookinator','google','secret'))
            self.assertEqual(search.call_args.kwargs['api_key'],'secret')
        with patch('mediainator.book_metadata_download.search',side_effect=ValueError('https://example?key=secret')):
            result=probe('bookinator','google','secret')
            self.assertNotIn('secret',result)
            self.assertIn('failed',result)

    def test_manual_url_never_sends_credentials(self):
        response=MagicMock();response.__enter__.return_value.read.return_value=b'<html>Hello</html>'
        with patch('mediainator.metadata_connection.build_opener') as opener:
            opener.return_value.open.return_value=response
            self.assertIn('reachable',probe('movieinator','movie','secret','https://example.org'))
            request=opener.return_value.open.call_args.args[0]
            self.assertNotIn('secret',str(request.headers))
            self.assertNotIn('Authorization',request.headers)
            self.assertEqual(opener.return_value.open.call_args.kwargs['timeout'],15)
        self.assertIn('failed',probe('movieinator','movie','secret','http://example.org'))

    def test_http_failure_and_invalid_api_response(self):
        from urllib.error import HTTPError
        with patch('mediainator.book_metadata_download.fetch',side_effect=HTTPError('https://example?key=secret',401,'secret',{},None)):
            result=probe('bookinator','google','secret')
            self.assertIn('Authentication failed',result);self.assertNotIn('secret',result)
        with patch('mediainator.book_metadata_download.fetch',return_value={'error': 'secret'}):
            self.assertIn('failed',probe('bookinator','google','secret'))

    def test_close_cancels_delivery_without_blocking(self):
        import threading
        entered=threading.Event();release=threading.Event()
        def slow(*args):
            entered.set();release.wait(2);return 'Late result'
        with tempfile.TemporaryDirectory() as directory:
            dialog=SettingsDialog(None,'bookinator',Preferences(Path(directory)/'online.sqlite','tester'))
            dialog.show()
            with patch('mediainator.metadata_connection.probe',side_effect=slow):
                dialog.test_connection(False)
                self.assertTrue(entered.wait(1))
                worker=dialog.worker
                dialog.close()
                self.assertTrue(worker.isInterruptionRequested())
                release.set();worker.wait(2000);QTest.qWait(20)
                self.assertNotEqual(dialog.status.text(),'Late result')
                self.assertIsNone(dialog.worker)

    def test_structured_page_test(self):
        response=MagicMock();response.__enter__.return_value.read.return_value=b'<script type="application/ld+json">{"@type":"Recipe","name":"Soup"}</script>'
        with patch('mediainator.metadata_connection.build_opener') as opener:
            opener.return_value.open.return_value=response
            self.assertIn('1 compatible',probe('recipeinator','structured',url='https://example.org'))

    def test_settings_buttons_all_modules_and_async_no_saved_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            prefs=Preferences(Path(directory)/'online.sqlite','tester')
            for module in BUILTINS:
                dialog=SettingsDialog(None,module,prefs)
                self.assertTrue(dialog.test_website.isEnabled())
                dialog.close()
            dialog=SettingsDialog(None,'bookinator',prefs)
            dialog.provider.setCurrentIndex(dialog.provider.findData('google'))
            dialog.credential.setText('test-key');dialog.remember_credential('test-key')
            self.assertEqual(SESSION_KEYS[('tester','bookinator','google')],'test-key')
            before=prefs.load('bookinator')
            with patch('mediainator.metadata_connection.probe',return_value='Test succeeded'):
                dialog.test_connection(False)
                for _ in range(100):
                    QTest.qWait(10)
                    if dialog.worker is None:break
                self.assertEqual(dialog.status.text(),'Test succeeded')
            self.assertEqual(prefs.load('bookinator'),before)
            dialog.close();SESSION_KEYS.clear()

if __name__=='__main__':unittest.main()
