#!/usr/bin/env python3
"""Check public releases and consume an owner-approved request on a Linux host."""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DATA = Path('/var/lib/cookingpup/data')
CURRENT = Path('/opt/cookingpup/current.env')
DEPLOY = '/usr/local/sbin/cookingpup-deploy'
REPOSITORY = 'freshjester1/HomeKitchen'
CONTAINER_UID = 10001
REQUEST = DATA / 'update-request.txt'
RESULT = DATA / 'update-result.json'
PROGRESS = DATA / 'update-progress.txt'
VERSION = re.compile(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}')
HEADERS = {'User-Agent':'CookingPup-host-update', 'Accept':'application/vnd.github+json'}


def version_parts(version):
    return tuple(map(int,version.split('.'))) if VERSION.fullmatch(version) else ()


def api_request(endpoint):
    url = f'https://api.github.com/repos/{REPOSITORY}/{endpoint}'
    with urlopen(Request(url,headers=HEADERS),timeout=15) as result:
        return json.load(result)


def release_assets(release):
    tag=release.get('tag_name','')
    if not isinstance(tag,str) or not tag.startswith('v') or not version_parts(tag[1:]) or release.get('draft') or release.get('prerelease'):
        raise ValueError('Latest release is not a stable version')
    version=tag[1:];archive=f'cookingpup-{version}-linux-amd64.tar.gz'
    assets={asset['name']:asset for asset in release.get('assets',[]) if asset.get('state')=='uploaded'}
    if archive not in assets or archive+'.sha256' not in assets:
        raise ValueError('Release archive and checksum are required')
    return version,archive,assets[archive]


def write_text(path,value):
    fd, filename=tempfile.mkstemp(prefix='.'+path.name+'-',dir=path.parent)
    temporary=Path(filename)
    try:
        with os.fdopen(fd,'w',encoding='ascii') as handle:handle.write(value)
        temporary.chmod(0o644)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_request(path):
    try:
        fd=os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd,'rb') as handle:
        info=os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=CONTAINER_UID or not 1<=info.st_size<=32:
            raise ValueError('Invalid update request file')
        version=handle.read(33).decode('ascii').strip()
    if not VERSION.fullmatch(version):raise ValueError('Invalid requested version')
    return version


def installed_version():
    line=CURRENT.read_text(encoding='ascii').strip()
    value=line.removeprefix('COOKINGPUP_VERSION=')
    if not version_parts(value):raise ValueError('Invalid installed version')
    return value


def rate_limited(error):
    return error.code==429 or error.code==403 and error.headers.get('X-RateLimit-Remaining')=='0'


def archive_url(version,archive):
    return f'https://github.com/{REPOSITORY}/releases/download/v{version}/{archive}'


def release_checksum(base,archive):
    with urlopen(base+'.sha256',timeout=15) as result:
        checksum=result.read(512).decode('ascii').strip().split()
    if len(checksum)!=2 or not re.fullmatch(r'[a-f0-9]{64}',checksum[0]) or checksum[1]!=archive:
        raise ValueError('Invalid release checksum')
    return checksum[0]


def web_release():
    base=f'https://github.com/{REPOSITORY}/releases'
    with urlopen(Request(base+'/latest',method='HEAD'),timeout=15) as result:
        latest=result.geturl().removeprefix(base+'/tag/v')
    if not version_parts(latest):raise ValueError('Latest release page did not return a stable tag')
    archive=f'cookingpup-{latest}-linux-amd64.tar.gz'
    url=archive_url(latest,archive)
    expected=release_checksum(url,archive)
    with urlopen(Request(url,method='HEAD'),timeout=20) as result:
        size=int(result.headers.get('Content-Length','0'))
    if not 0<size<=256*1024**2:raise ValueError('Unexpected archive size')
    return latest,archive,{'size':size,'digest':'sha256:'+expected}


def latest_release():
    try:
        version,archive,asset=release_assets(api_request('releases/latest'))
    except HTTPError as error:
        if not rate_limited(error):raise
        version,archive,asset=web_release()
    write_text(DATA / 'latest-release.txt',version+'\n')
    return version,archive,asset


def release_commit(version):
    try:
        commit=api_request(f'commits/v{version}').get('sha','')
    except HTTPError as error:
        if not rate_limited(error):raise
        ref=f'refs/tags/v{version}'
        output=subprocess.check_output(['git','ls-remote',f'https://github.com/{REPOSITORY}.git',ref,ref+'^{}'],
                                       env={**os.environ,'GIT_TERMINAL_PROMPT':'0'},text=True,timeout=20)
        refs=dict(reversed(line.split()) for line in output.splitlines() if line.strip())
        commit=refs.get(ref+'^{}',refs.get(ref,''))
    if not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('Invalid release commit')
    return commit


def install(version,archive,asset):
    if shutil.disk_usage(CURRENT.parent).free<2*1024**3:raise ValueError('Insufficient disk space')
    commit=release_commit(version)
    base=archive_url(version,archive)
    expected=release_checksum(base,archive)
    if asset.get('digest') and asset['digest']!='sha256:'+expected:raise ValueError('GitHub digest does not match checksum')
    size=asset.get('size',0)
    if type(size) is not int or not 0<size<=256*1024**2:raise ValueError('Unexpected archive size')
    with tempfile.TemporaryDirectory(prefix='cookingpup-update-') as folder:
        output=Path(folder)/archive;digest=hashlib.sha256();length=0
        with urlopen(base,timeout=30) as source,output.open('wb') as target:
            while chunk:=source.read(1024**2):
                length+=len(chunk)
                if length>size:raise ValueError('Archive exceeds published size')
                digest.update(chunk);target.write(chunk)
        if length!=size or digest.hexdigest()!=expected:raise ValueError('Archive check failed')
        subprocess.run([DEPLOY,'update-image','v'+version,str(output),expected,commit],check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('check','apply','install'))
    parser.add_argument('version',nargs='?')
    args=parser.parse_args()
    if args.action=='check':
        print('Published release v'+latest_release()[0]);return
    queued=args.action=='apply';requested=None;success=False
    try:
        try:
            requested=read_request(REQUEST) if queued else args.version
        except (ValueError,OSError):
            if queued:REQUEST.unlink(missing_ok=True)
            raise
        if not requested:
            if queued:return
            raise ValueError('Expected a version to install')
        version,archive,asset=latest_release()
        current=installed_version()
        if requested!=version or version_parts(version)<version_parts(current):
            raise ValueError('Request does not match a current stable release')
        if version_parts(version)>version_parts(current):
            if queued:
                write_text(PROGRESS,requested+'\n')
            install(version,archive,asset)
        success=True
    finally:
        if queued and (requested or REQUEST.is_symlink()):
            if requested:write_text(RESULT,json.dumps({'version':requested,'success':success})+'\n')
            REQUEST.unlink(missing_ok=True)
            PROGRESS.unlink(missing_ok=True)


if __name__=='__main__':main()
