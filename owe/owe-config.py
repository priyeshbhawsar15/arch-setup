#!/usr/bin/env python3
"""Keep this setup's keys in OWE's config.toml: the [span] group from the host
profile's wallpaperSpan roles, and [render] audio = false. Every other line,
including comments, is left as it is. Managed lines follow a marker comment so
--clear removes exactly what --write added."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

MARK = '# Managed by arch-setups/install-owe-span.sh'
SECTION = re.compile(r'^\s*\[([^\[\]]+)\]\s*(#.*)?$')
KEY = re.compile(r'^\s*([A-Za-z0-9_-]+)\s*=')


def span_names(layout):
    """OWE names a monitor by its full description or connector."""
    roles = layout['monitors']
    names = []
    for role in layout.get('wallpaperSpan', []):
        entry = roles[role]
        name = entry.get('description') or entry.get('connector')
        if not name:
            # A dynamic selector such as "primary" has no stable name.
            return []
        names.append(name)
    return names if len(names) >= 2 else []


def managed(layout):
    names = span_names(layout)
    groups = '[' + ', '.join(json.dumps(n) for n in names) + ']'
    return [('span', 'groups', 'groups = ' + ('[' + groups + ']' if names else '[]')),
            ('render', 'audio', 'audio = false')]


def bracket_depth(text):
    depth, quoted, escaped = 0, False, False
    for char in text:
        if escaped:
            escaped = False
        elif char == '\\' and quoted:
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char == '#':
            break
        elif not quoted and char == '[':
            depth += 1
        elif not quoted and char == ']':
            depth -= 1
    return depth


def entries(lines):
    """Split lines into (section, key, first, last) entries; key is None for
    lines that are not a key, a multiline array counts as one entry."""
    section, result, i = '', [], 0
    while i < len(lines):
        line = lines[i]
        header = SECTION.match(line)
        if header:
            section = header.group(1).strip()
            result.append((section, None, i, i, 'header'))
            i += 1
            continue
        key = KEY.match(line)
        if key:
            end, depth = i, bracket_depth(line.split('=', 1)[1])
            while depth > 0 and end + 1 < len(lines):
                end += 1
                depth += bracket_depth(lines[end])
            result.append((section, key.group(1), i, end, 'key'))
            i = end + 1
            continue
        result.append((section, None, i, i, 'mark' if line.strip() == MARK else 'other'))
        i += 1
    return result


def strip(lines, keys, unmarked):
    """Drop managed entries (and their markers). With unmarked, also drop the
    user's own lines for those keys, so a write never leaves a duplicate."""
    drop = set()
    parsed = entries(lines)
    for index, (section, key, first, last, kind) in enumerate(parsed):
        marked = index > 0 and parsed[index - 1][4] == 'mark'
        if kind == 'key' and (section, key) in keys and (marked or unmarked):
            drop.update(range(first, last + 1))
            if marked:
                drop.add(parsed[index - 1][2])
        elif kind == 'mark' and (index + 1 >= len(parsed) or parsed[index + 1][4] != 'key'):
            drop.add(first)
    return [line for i, line in enumerate(lines) if i not in drop]


def drop_empty_sections(lines):
    out, i = [], 0
    while i < len(lines):
        if SECTION.match(lines[i]):
            j = i + 1
            while j < len(lines) and not SECTION.match(lines[j]) and not lines[j].strip():
                j += 1
            if j >= len(lines) or SECTION.match(lines[j]):
                while out and not out[-1].strip():
                    out.pop()
                i = j
                continue
        out.append(lines[i])
        i += 1
    while out and not out[-1].strip():
        out.pop()
    return out


def write(text, wanted):
    lines = strip(text.splitlines(), {(s, k) for s, k, _ in wanted}, unmarked=True)
    for section, _, line in wanted:
        header = next((i for i, l in enumerate(lines) if (m := SECTION.match(l)) and m.group(1).strip() == section), None)
        if header is None:
            while lines and not lines[-1].strip():
                lines.pop()
            lines += ([''] if lines else []) + ['[' + section + ']', MARK, line]
        else:
            lines[header + 1:header + 1] = [MARK, line]
    return '\n'.join(lines) + '\n'


def clear(text, wanted):
    lines = strip(text.splitlines(), {(s, k) for s, k, _ in wanted}, unmarked=False)
    lines = drop_empty_sections(lines)
    return '\n'.join(lines) + '\n' if lines else ''


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.config.toml.')
    with os.fdopen(fd, 'w') as out:
        out.write(text)
    os.chmod(temporary, 0o644)
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout', required=True, type=Path)
    parser.add_argument('--config', required=True, type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--write', action='store_true')
    action.add_argument('--clear', action='store_true')
    args = parser.parse_args()
    try:
        wanted = managed(json.loads(args.layout.read_text()))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print('Cannot read the host layout: ' + str(error), file=sys.stderr)
        return 2
    current = args.config.read_text() if args.config.exists() else ''
    if args.clear:
        if args.config.exists():
            result = clear(current, wanted)
            if result != current:
                save(args.config, result)
        return 0
    result = write(current, wanted)
    if args.check:
        return 0 if result == current else 1
    if result != current:
        save(args.config, result)
    return 0


if __name__ == '__main__':
    sys.exit(main())
