"""Limited filesystem interface between the bot and the Linux host updater."""

import json
import os
import re
import tempfile
from pathlib import Path


REQUEST = 'update-request.txt'
RESULT = 'update-result.json'
PROGRESS = 'update-progress.txt'
MESSAGE = 'update-message.json'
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


def read_payload(directory, filename):
    try:
        result = json.loads((directory / filename).read_text(encoding='ascii'))
    except (OSError, ValueError):
        return None
    if not isinstance(result, dict) or not isinstance(result.get('version'), str):
        return None
    return result if VERSION.fullmatch(result['version']) else None


def release_result(directory):
    result = read_payload(directory, RESULT)
    if not result or type(result.get('success')) is not bool:
        return None
    return result


def requested_release(directory, filename=REQUEST):
    try:
        version = (directory / filename).read_text(encoding='ascii').strip()
    except (OSError, UnicodeError):
        return None
    return version if VERSION.fullmatch(version) else None


def release_message(directory):
    result = read_payload(directory, MESSAGE)
    if not result or not all(type(result.get(key)) is int and result[key]>0 for key in ('chat_id','message_id')):
        return None
    return result


def remember_release_message(directory, message):
    fd, filename = tempfile.mkstemp(prefix='.update-message-', dir=directory)
    temporary = Path(filename)
    try:
        with os.fdopen(fd, 'w', encoding='ascii') as handle:
            json.dump(message, handle)
        temporary.replace(directory / MESSAGE)
    finally:
        temporary.unlink(missing_ok=True)
