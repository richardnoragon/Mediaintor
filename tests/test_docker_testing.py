"""Host launcher contract: private localhost desktop and explicit data mounts."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[1]/'packaging/docker/tester.py'
spec=importlib.util.spec_from_file_location('tester',PATH)
tester=importlib.util.module_from_spec(spec);spec.loader.exec_module(tester)


class TestingLauncherTests(unittest.TestCase):
    def test_runtime_arguments_limit_host_access(self):
        with patch.object(tester.os,'getuid',return_value=1234),patch.object(tester.os,'getgid',return_value=2345):
            args=tester.run_args(dict(image_id='sha256:example'),Path('/tmp/testing'),6081,'Abcd1234')
        self.assertIn('127.0.0.1:6081:6080',args)
        self.assertIn('1234:2345',args)
        self.assertIn('--read-only',args);self.assertIn('no-new-privileges',args)
        self.assertEqual(sum('type=bind' in a for a in args),2)
        self.assertFalse(any('docker.sock' in a or '/run/user' in a or '/tmp/.X11-unix' in a for a in args))
        self.assertEqual(args[-1],'sha256:example')

    def test_load_rejects_corrupt_archive_before_docker_load(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'image.tar.gz').write_bytes(b'broken')
            response=type('Response',(),dict(returncode=1))()
            with patch.object(tester,'BASE',root),patch.object(tester,'docker',return_value=response) as call:
                with self.assertRaisesRegex(ValueError,'checksum'):
                    tester.load_image(dict(image_id='sha256:example',archive='image.tar.gz',sha256='bad'))
                self.assertEqual(call.call_count,1)

    def test_load_rejects_archive_outside_kit(self):
        response=type('Response',(),dict(returncode=1))()
        with patch.object(tester,'docker',return_value=response):
            with self.assertRaisesRegex(ValueError,'missing'):
                tester.load_image(dict(image_id='sha256:example',archive='../other.tar.gz',sha256='bad'))


if __name__=='__main__':unittest.main()
