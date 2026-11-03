#!/usr/bin/env python3
"""Load and run the shared Media-inator testing image on a Linux Docker host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import string
import subprocess
import sys
import time
import webbrowser

BASE = Path(__file__).resolve().parent
NAME = 'mediainator-kubuntu-testing'


def docker(*args, capture=False, check=True):
    result = subprocess.run(['docker', *args], text=True, capture_output=capture)
    if check and result.returncode:
        raise ValueError((result.stderr or '').strip() or 'Docker command failed. Check Docker access and the container logs.')
    return result


def manifest():
    value = json.loads((BASE/'release.json').read_text())
    if not str(value['image_id']).startswith('sha256:'): raise ValueError('Invalid image identity in release.json.')
    return value


def load_image(release):
    if docker('image','inspect',release['image_id'],capture=True,check=False).returncode == 0: return
    archive = BASE/release['archive']
    if archive.parent != BASE or not archive.is_file(): raise ValueError('The image archive is missing from this testing kit.')
    with archive.open('rb') as stream:
        checksum = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            checksum.update(chunk)
        digest = checksum.hexdigest()
    if digest != release['sha256']: raise ValueError('Image archive checksum failed. Copy the testing kit again.')
    docker('load','--input',str(archive))
    docker('image','inspect',release['image_id'],capture=True)


def run_args(release, root, port, password):
    uid, gid = os.getuid(), os.getgid()
    return ['run','--detach','--name',NAME,'--init','--read-only',
            '--cap-drop','ALL','--security-opt','no-new-privileges',
            '--user',f'{uid}:{gid}','--shm-size','256m',
            '--tmpfs',f'/tmp:rw,nosuid,nodev,mode=1777',
            '--publish',f'127.0.0.1:{port}:6080',
            '--mount',f'type=bind,src={root/"home"},dst=/home/tester',
            '--mount',f'type=bind,src={root/"shared"},dst=/data',
            '--env','USER=tester','--env','LOGNAME=tester',
            '--env','VNC_PASSWORD='+password, release['image_id']]


def start(args):
    release=manifest();load_image(release)
    current=docker('container','inspect',NAME,capture=True,check=False)
    if current.returncode == 0:
        info=json.loads(current.stdout)[0]
        if info['State']['Running']: raise ValueError('The testing desktop is already running. Use status, or stop it before starting again.')
        docker('rm',NAME,capture=True)
    root=args.data_dir.expanduser().resolve();root.mkdir(parents=True,exist_ok=True)
    for folder in ('home','shared'): (root/folder).mkdir(exist_ok=True)
    password=''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(8))
    docker(*run_args(release,root,args.port,password))
    print('Starting the testing desktop…',flush=True)
    for _ in range(90):
        info=json.loads(docker('container','inspect',NAME,capture=True).stdout)[0]
        if not info['State']['Running']: raise ValueError('The desktop exited during startup. Run python3 tester.py logs for details.')
        if info['State'].get('Health',{}).get('Status')=='healthy': break
        time.sleep(1)
    else: raise ValueError('Desktop startup timed out. Run python3 tester.py logs for details.')
    url=f'http://127.0.0.1:{args.port}/vnc.html?autoconnect=1&resize=remote'
    session=dict(url=url,password=password,data_directory=str(root))
    private=root/'session.json'
    descriptor=os.open(private,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(descriptor,'w') as stream: json.dump(session,stream,indent=2)
    os.chmod(private,0o600)
    print(f'\nDesktop: {url}\nVNC password: {password}\nShared files: {root/"shared"}\nAllow up to one minute for the first start.\nStop after saving documents: python3 tester.py stop')
    if not args.no_browser: webbrowser.open(url)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['start','stop','status','logs','load'])
    parser.add_argument('--data-dir',type=Path,default=BASE/'test-data')
    parser.add_argument('--port',type=int,default=6080)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if not 1024 <= args.port <= 65535: parser.error('Choose a port between 1024 and 65535.')
    if os.getuid() == 0: parser.error('Run this launcher as your normal desktop user; configure Docker access first.')
    try:
        docker('info',capture=True)
        if args.action=='start':start(args)
        elif args.action=='load':load_image(manifest())
        elif args.action=='stop':docker('stop','--time','30',NAME)
        elif args.action=='logs':docker('logs','--tail','150',NAME)
        elif args.action=='status':docker('ps','-a','--filter','name=^/'+NAME+'$','--format','table {{.Names}}\t{{.Status}}\t{{.Ports}}')
    except (OSError,ValueError,KeyError) as exc:
        print('Error: '+str(exc)+'\nDocker must be installed, running, and accessible to your normal user. See README.md.',file=sys.stderr);return 1
    return 0


if __name__=='__main__':raise SystemExit(main())
