"""Explicitly registered disposable labs and verified reset baselines."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone

MARKER='.sample-lab.json'


def files(root):
    result={}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():raise ValueError('Sample Lab baselines cannot contain symbolic links.')
        if path.is_file():result[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def configuration(root):
    root=Path(root).absolute()
    if root.is_symlink() or root.resolve()!=root:raise ValueError('Sample Lab must use a direct folder path.')
    value=json.loads((root/MARKER).read_text())
    if value.get('purpose')!='mediainator-sample-lab' or value.get('root')!=str(root):
        raise ValueError('This folder is not a registered Sample Lab.')
    return root,value


def register(root, preserve_profile=False):
    root=Path(root).resolve()
    if not (root/'lab.json').is_file():raise ValueError('Sample Lab catalog manifest is missing.')
    baseline=root.with_name(root.name+'.baseline')
    if baseline.exists():raise ValueError('Baseline already exists; refusing to replace it.')
    marker=dict(purpose='mediainator-sample-lab',root=str(root),preserve_profile=preserve_profile)
    (root/MARKER).write_text(json.dumps(marker,indent=2))
    files(root)  # Reject links before copying anything.
    try:
        shutil.copytree(root,baseline)
        (baseline/'.baseline-hashes.json').write_text(json.dumps(files(baseline),sort_keys=True))
    except BaseException:
        if baseline.exists():shutil.rmtree(baseline)
        raise
    return baseline


def restore(root):
    """Caller must hold the external lab lock and stop all lab processes first."""
    root,config=configuration(root)
    baseline=root.with_name(root.name+'.baseline')
    if baseline.is_symlink():raise ValueError('Baseline must not be a link.')
    _,saved=configuration_for_baseline(baseline,root)
    expected=json.loads((baseline/'.baseline-hashes.json').read_text())
    actual=files(baseline);actual.pop('.baseline-hashes.json',None)
    if actual!=expected:raise ValueError('Baseline verification failed. No test data was reset.')
    stage=Path(tempfile.mkdtemp(prefix=root.name+'.reset-',dir=root.parent))
    backup=root.with_name(root.name+'.before-reset-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    try:
        shutil.copytree(baseline,stage,dirs_exist_ok=True)
        (stage/'.baseline-hashes.json').unlink()
        if files(stage)!=expected:raise ValueError('Restored files did not match the verified baseline.')
        root.rename(backup)
        try:stage.rename(root)
        except BaseException:
            backup.rename(root);raise
    finally:
        if stage.exists():shutil.rmtree(stage)
    return backup


def configuration_for_baseline(baseline,root):
    value=json.loads((baseline/MARKER).read_text())
    if value.get('purpose')!='mediainator-sample-lab' or value.get('root')!=str(root):
        raise ValueError('Baseline belongs to a different lab.')
    return baseline,value


def available(settings_path):
    value=os.environ.get('MEDIAINATOR_SAMPLE_LAB')
    if not value:return None
    try:
        root,_=configuration(value)
        if Path(settings_path).resolve()!=root/'profile/config/Media-inator/Media-inator/Hub.db':return None
        baseline=root.with_name(root.name+'.baseline')
        configuration_for_baseline(baseline,root)
        if not (baseline/'.baseline-hashes.json').is_file():return None
        return root
    except (OSError,ValueError,TypeError):return None


def usage_lock(root):
    import fcntl
    stream=Path(root).with_name(Path(root).name+'.users.lock').open('a')
    try:fcntl.flock(stream,fcntl.LOCK_SH|fcntl.LOCK_NB)
    except OSError:
        stream.close();raise ValueError('Sample Lab is being reset. Retry after the reset finishes.')
    return stream
