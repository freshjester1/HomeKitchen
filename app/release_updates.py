"""Limited filesystem interface between the bot and the Linux host updater."""

import json
import os
import re
import tempfile
from pathlib import Path


REQUEST = 'update-request.txt'
RESULT = 'update-result.json'
VERSION = re.compile(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}')


def version_parts(version):
    value = (version or '').removeprefix('v')
    return tuple(map(int, value.split('.'))) if VERSION.fullmatch(value) else ()


def available_release(directory, installed):
    try:
        latest = (directory / 'latest-release.txt').read_text(encoding='ascii').strip().removeprefix('v')
    except (OSError, UnicodeError):
        return None
    return latest if version_parts(latest) > version_parts(installed) else None


def queue_release(directory, requested, installed):
    if not VERSION.fullmatch(requested) or requested != available_release(directory, installed):
        return False
    fd, filename = tempfile.mkstemp(prefix='.update-', dir=directory)
    temporary = Path(filename)
    try:
        with os.fdopen(fd, 'w', encoding='ascii') as handle:
            handle.write(requested + '\n')
        # A hard link publishes a complete file and refuses to replace an active request.
        try:
            os.link(temporary, directory / REQUEST)
        except FileExistsError:
            return False
        return True
    finally:
        temporary.unlink(missing_ok=True)


def release_result(directory):
    try:
        result = json.loads((directory / RESULT).read_text(encoding='ascii'))
    except (OSError, ValueError):
        return None
    if not isinstance(result, dict) or not isinstance(result.get('version'), str):
        return None
    if not VERSION.fullmatch(result['version']) or type(result.get('success')) is not bool:
        return None
    return result
