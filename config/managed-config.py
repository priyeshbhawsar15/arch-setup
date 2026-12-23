#!/usr/bin/env python3
"""Edit owned top-level menu keys without discarding JSONC comments or siblings."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import time

LEXEME = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[{}\[\]:,]|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null', re.S)


# Shibumi removes everything between its markers before parsing the menu, so no
# comma another entry depends on may end up inside.
SHIBUMI_BLOCK_START = '// shibumi-picker-routing-start'


def parse_menu(text):
    """Validate JSONC and retain token spans used for surgical edits."""
    tokens = []
    clean = list(text)
    for match in LEXEME.finditer(text):
        value = match.group()
        if value.startswith(('//', '/*')):
            clean[match.start():match.end()] = ['\n' if c == '\n' else ' ' for c in value]
        else:
            tokens.append((value, match.start(), match.end()))
    for index, token in enumerate(tokens[:-1]):
        if token[0] == ',' and tokens[index + 1][0] in ('}', ']'):
            clean[token[1]] = ' '
    data = json.loads(''.join(clean))
    if not isinstance(data, dict):
        raise ValueError('menu must be a JSONC object')
    entries = {}
    index = 1
    previous_comma = None
    while index < len(tokens) - 1:
        key = json.loads(tokens[index][0])
        key_start = tokens[index][1]
        index += 2  # key and colon
        value_start = tokens[index][1]
        depth = 0
        while True:
            token = tokens[index]
            if token[0] in ('{', '['):
                depth += 1
            elif token[0] in ('}', ']'):
                depth -= 1
            index += 1
            if depth == 0:
                break
        value_end = tokens[index - 1][2]
        comma = tokens[index][1] if tokens[index][0] == ',' else None
        if key in entries:
            raise ValueError(f'duplicate menu key: {key}')
        entries[key] = (key_start, value_start, value_end, comma, previous_comma)
        if comma is not None:
            previous_comma = comma
            index += 1
    return data, entries, tokens[-1][1]


def foreign_block_start(text):
    """Offset of Shibumi's generated block, or None when there is none."""
    for match in LEXEME.finditer(text):
        if match.group().strip() == SHIBUMI_BLOCK_START:
            return match.start()
    return None


def merge_key(text, key, value):
    data, entries, closing = parse_menu(text)
    if key in data and data[key] == value:
        return text
    encoded = json.dumps(value, ensure_ascii=False, separators=(', ', ': '))
    if key in entries:
        _, start, end, _, _ = entries[key]
        return text[:start] + encoded + text[end:]
    member = json.dumps(key, ensure_ascii=False) + ': ' + encoded
    block = foreign_block_start(text)
    if block is not None:
        above = [entry for entry in entries.values() if entry[0] < block]
        if not above:
            return text[:block] + member + ',\n  ' + text[block:]
        _, _, end, comma, _ = above[-1]
        if comma is not None and comma < block:
            return text[:comma + 1] + '\n  ' + member + ',' + text[comma + 1:]
        return text[:end] + ',\n  ' + member + text[end:]
    if entries:
        last = next(reversed(entries.values()))
        if last[3] is None:
            text = text[:last[2]] + ',' + text[last[2]:]
            closing += 1
    addition = '\n  ' + member + '\n'
    return text[:closing] + addition + text[closing:]


def remove_key(text, key):
    _, entries, _ = parse_menu(text)
    if key not in entries:
        return text
    start, _, end, following_comma, previous_comma = entries[key]
    if following_comma is not None:
        # Keep anything between the value and its comma: another tool's
        # comment markers can sit there (Shibumi's picker routing does).
        return text[:start] + text[end:following_comma] + text[following_comma + 1:]
    text = text[:start] + text[end:]
    if previous_comma is not None:
        text = text[:previous_comma] + text[previous_comma + 1:]
    return text


ANY_CONTENT = object()


def replace_atomic(path, text, original=ANY_CONTENT):
    state = Path(os.environ.get('XDG_STATE_HOME') or str(Path.home() / '.local/state')) / 'arch-setups'
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / 'configuration.lock').open('a') as lock:
        os.chmod(lock.name, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = path.read_bytes() if path.exists() else None
        if original is not ANY_CONTENT and current != original:
            raise ValueError('configuration changed concurrently; retry')
        _replace_atomic(path, text, current)


def _replace_atomic(path, text, original):
    if path.is_symlink():
        raise ValueError(f'refusing to replace symlinked menu: {path}')
    parse_menu(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    if path.exists():
        state = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
        parent = state / 'arch-setups/backups'
        parent.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix=f'menu-{time.time_ns()}-', dir=parent))
        shutil.copy2(path, backup / path.name)
        print(f'Menu backup: {backup}', file=sys.stderr)
    fd, temporary = tempfile.mkstemp(prefix=f'.{path.name}.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchmod(stream.fileno(), mode)
        if (path.read_bytes() if path.exists() else None) != original:
            raise ValueError('configuration changed during write; retry')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('merge-menu', 'check-menu'):
        command = sub.add_parser(name)
        command.add_argument('path', type=Path)
        command.add_argument('entries', type=json.loads)
        command.add_argument('--keep-existing', action='append', default=[])
    command = sub.add_parser('remove-menu')
    command.add_argument('path', type=Path)
    command.add_argument('keys', nargs='+')
    command.add_argument('--empty-parent')
    args = parser.parse_args()
    original_bytes = args.path.read_bytes() if args.path.exists() else None
    original = original_bytes.decode() if original_bytes is not None else '{\n}\n'
    data, _, _ = parse_menu(original)
    if args.command == 'check-menu':
        return 0 if args.path.exists() and all(data.get(k) == v for k, v in args.entries.items()) else 1
    text = original
    if args.command == 'merge-menu':
        if not isinstance(args.entries, dict):
            raise ValueError('entries must be an object')
        for key, value in args.entries.items():
            if key in args.keep_existing and key in data:
                continue
            text = merge_key(text, key, value)
    else:
        for key in args.keys:
            text = remove_key(text, key)
        if args.empty_parent:
            remaining, _, _ = parse_menu(text)
            if not any(k.startswith(args.empty_parent + '.') for k in remaining):
                text = remove_key(text, args.empty_parent)
    if text != original or not args.path.exists():
        replace_atomic(args.path, text, original_bytes)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f'managed-config: {error}', file=sys.stderr)
        sys.exit(2)
