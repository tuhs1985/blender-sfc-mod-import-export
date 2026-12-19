"""Unreal wrapper material contract. No bpy or wrapper installation required."""
import hashlib
import json
import re
import os
import stat
from pathlib import Path, PureWindowsPath
from typing import NamedTuple
from functools import lru_cache

SCHEMA = 'sfc.ue.material-mod.v1'
KINDS = ('image', 'roughness')
IMAGE_LIMIT = 128 * 1024 * 1024
MANIFEST_LIMIT = 1024 * 1024


class Binding(NamedTuple):
    target: str
    original: Path
    kind: str
    replacement: Path
    expected_source: str = ''


def relative(name):
    if not isinstance(name, str) or not 0 < len(name) <= 1024:
        raise ValueError('Expected a local relative name')
    name = name.replace('\\', '/')
    for part in name.split('/'):
        if (not part or part.endswith((' ', '.')) or re.search(r'[\0-\x1f<>:"|?*]', part)
                or (os.path.isreserved(part) if hasattr(os.path, 'isreserved') else PureWindowsPath(part).is_reserved())):
            raise ValueError(f'Unsafe pack path: {name}')
    return name.casefold()


def safe(path):
    """Reject redirected pack directories before accessing their children."""
    if str(path).startswith(('\\\\', '//')):
        raise ValueError('Choose a local pack folder')
    for part in (*reversed(path.parents), path):
        try:
            s = part.lstat()
        except FileNotFoundError:
            break
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'Redirected pack path: {part}')
    return path


def pack_folder(root, mod_id):
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,63}', mod_id):
        raise ValueError('Pack ID needs 1–64 lowercase letters, numbers, dots, underscores or dashes. Start with a letter or number.')
    return safe(root / 'mods' / relative(mod_id))


def target(path, folder):
    if folder.strip():
        name = folder.strip().replace('\\', '/')
        if not name.casefold().startswith('assets/models/'):
            name = 'assets/models/' + name
        return relative(name + '/' + path.name)
    parts = path.parts
    for i in reversed(range(len(parts) - 2)):
        if [x.casefold() for x in parts[i:i+2]] == ['assets', 'models']:
            return relative('/'.join(parts[i:]))
    raise ValueError(f'Set Game folder for staged textures such as {path.name}')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit=IMAGE_LIMIT):
    if not path.is_file() or not 0 < path.stat().st_size <= limit:
        raise ValueError(f'Missing, empty or oversized file: {path}')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise ValueError(f'Invalid size: {path}')
    return data


def _key(name, kind):
    name = relative(name)
    if not name.startswith('assets/models/') or kind not in KINDS:
        raise ValueError(f'Unsupported override: {name} ({kind})')
    return name, kind


def _version(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 128:
        raise ValueError('Pack version needs 1–128 characters')
    return value


def read_manifest(path):
    doc = json.loads(read(safe(path), MANIFEST_LIMIT))
    if not isinstance(doc, dict) or doc.get('schema') != SCHEMA or not isinstance(doc.get('overrides'), list):
        raise ValueError(f'Expected {SCHEMA} in {path.name}')
    _version(doc.get('version'))
    result = {}
    for row in doc['overrides']:
        if not isinstance(row, dict):
            raise ValueError('Invalid override record')
        key = _key(row.get('target'), row.get('kind'))
        if key in result:
            raise ValueError(f'Duplicate override: {key}')
        relative(row.get('file'))
        file = safe(path.parent / row['file'].replace('\\', '/'))
        if (not isinstance(row.get('source'), str) or not re.fullmatch('[0-9a-f]{64}', row['source'])
                or digest(read(file)) != row.get('sha256')):
            raise ValueError(f'Invalid source or changed replacement: {file.name}')
        result[key] = row['source'], file
    return result


def validate_images(bindings, probe):
    probe = lru_cache(maxsize=None)(probe)
    sizes = {}
    for row in bindings:
        key = relative(row.target), row.kind
        if key not in sizes:
            sizes[key] = probe(row.replacement, row.kind == 'roughness')
    for binding in bindings:
        if binding.kind == 'roughness':
            name = relative(binding.target)
            size = sizes.get((name, 'image')) or probe(binding.original, False)
            if size != sizes[name, 'roughness']:
                raise ValueError(f'Roughness dimensions must match effective colour for {name}')


def build(folder, version, bindings, probe):
    """Plan immutable images first, then publish the manifest last."""
    @lru_cache(maxsize=None)
    def source_hash(path):
        return digest(read(path))

    bindings = list(bindings)
    entries, sources, outputs = {}, {}, {}
    for binding in bindings:
        name, kind = key = _key(binding.target, binding.kind)
        source = source_hash(binding.original)
        if binding.expected_source and binding.expected_source != source:
            raise ValueError(f'Classic source changed during export: {name}')
        data = read(binding.replacement)
        sha = digest(data)
        if sources.setdefault(name, source) != source or (key in entries and entries[key]['sha256'] != sha):
            raise ValueError(f'Conflicting {kind} assignments for {name}')
        if key in entries:
            continue
        suffix = binding.replacement.suffix.lower()
        filename = sha + suffix
        relative(filename)
        dest = safe(folder / filename)
        if dest.exists():
            if digest(read(dest)) != sha:
                raise ValueError(f'Changed pack asset: {dest}')
        else:
            outputs.setdefault(dest, data)
        entries[key] = dict(target=name, kind=kind, source=source, file=filename, sha256=sha)
    if not entries:
        raise ValueError('Assign at least one replacement in Material Properties > SFC Modernization')
    validate_images(bindings, probe)
    doc = dict(schema=SCHEMA, version=_version(version), overrides=[entries[k] for k in sorted(entries)])
    raw = (json.dumps(doc, indent=2) + '\n').encode()
    if len(raw) > MANIFEST_LIMIT:
        raise ValueError('Pack manifest exceeds 1 MiB')
    outputs[safe(folder / 'mod.json')] = raw
    return outputs
