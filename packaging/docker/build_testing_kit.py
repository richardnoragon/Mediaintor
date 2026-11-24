"""Build/export a shareable x86_64 Kubuntu testing kit from the current source."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tools.build_package import build


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'dist/kubuntu-testing-kit')
    today=datetime.now(ZoneInfo('Europe/Berlin')).date()
    parser.add_argument('--image',default='mediainator:kubuntu-test-'+today.strftime('%Y%m%d'))
    parser.add_argument('--skip-build',action='store_true',help='Export an already built image.')
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='mediainator-docker-build-') as folder:
        context=Path(folder)
        if not args.skip_build:
            package,digest=build(context);shutil.copyfile(package,context/'candidate.tar.gz')
            for name in ('Dockerfile.testing','testing_entrypoint.py','testing_session.py','launch_testing_app.py'):
                shutil.copyfile(ROOT/'packaging/docker'/name,context/name)
            subprocess.run(['docker','build','--platform','linux/amd64','--build-arg','PACKAGE_SHA256='+digest,
                '-f',str(context/'Dockerfile.testing'),'-t',args.image,str(context)],check=True)
        identity=json.loads(subprocess.check_output(['docker','image','inspect',args.image],text=True))[0]
        subprocess.run(['docker','run','--rm','--network','none','--read-only',
            '--cap-drop','ALL','--security-opt','no-new-privileges',
            '--tmpfs','/tmp:rw,nosuid,nodev,mode=1777',
            '--tmpfs','/home/tester:rw,nosuid,nodev,mode=1777',
            identity['Id'],'verify'],check=True)
        archive=output/'mediainator-image.tar.gz'
        raw=context/'image.tar'
        subprocess.run(['docker','save','--output',str(raw),args.image],check=True)
        import gzip
        with raw.open('rb') as source,gzip.open(archive,'wb',compresslevel=3) as target:shutil.copyfileobj(source,target,1024*1024)
        digest=sha256(archive)
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        source_dirty=bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip())
        source_archive=output/'mediainator-source.tar.gz'
        source_paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
        with tarfile.open(source_archive,'w:gz') as packed:
            for name in sorted(set(source_paths)-{''}):
                path=ROOT/name
                if path.is_file(): packed.add(path,arcname='mediainator-source/'+name,recursive=False)
        release=dict(image=args.image,image_id=identity['Id'],architecture=identity['Architecture'],
                     archive=archive.name,sha256=digest,application='Media-inator / Paperinator',
                     release_date=today.isoformat(),source_commit=source_commit,source_dirty=source_dirty,
                     source_archive=source_archive.name,source_sha256=sha256(source_archive),
                     host='Linux on x86_64 with Docker Engine, Python 3 and a browser')
        (output/'release.json').write_text(json.dumps(release,indent=2)+'\n')
        shutil.copyfile(ROOT/'packaging/docker/tester.py',output/'tester.py')
        shutil.copyfile(ROOT/'packaging/docker/TESTER_README.md',output/'README.md')
        shutil.copyfile(ROOT/'packaging/docker/DEVELOPER_README.md',output/'DEVELOPER.md')
        names=['mediainator-image.tar.gz','mediainator-source.tar.gz','release.json','tester.py','README.md','DEVELOPER.md']
        (output/'SHA256SUMS').write_text(''.join(sha256(output/name)+'  '+name+'\n' for name in names))
        bundle=output.with_suffix('.tar')
        with tarfile.open(bundle,'w') as packed:
            for name in names+['SHA256SUMS']:packed.add(output/name,arcname=output.name+'/'+name)
        print('Share this file: '+str(bundle),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
