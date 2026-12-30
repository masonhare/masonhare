"""Count source additions from pushed, account-attributed Git history.

Only the final percentages belong in the public profile. No checkout, build,
external diff drivers, submodules, forks' workflows or repository scripts run.
"""
import base64
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

LANGUAGES = json.loads(Path(__file__).with_name('languages.json').read_text(encoding='utf-8'))
RULES = {suffix: language for language, keys in LANGUAGES.items() for suffix in keys}
SKIP_DIRS = frozenset("""
    .git .next .nuxt .output .angular .venv .tox .gradle .yarn .pnpm-store
    .cache .vs .idea .parcel-cache .pytest_cache .svelte-kit .ipynb_checkpoints __pycache__
    node_modules bower_components vendor vendors third_party third-party thirdparty
    external deps site-packages venv virtualenv dist build coverage htmlcov target
    out obj generated __generated__ _generated codegen deriveddata pods
""".split())
GENERATED = re.compile(
    r'(\.min\.|\.bundle\.|\.generated\.|\.gen\.|\.g\.cs$|\.designer\.cs$|'
    r'\.pb\.|_pb2(_grpc)?\.py$|^zz_generated|^bundle\.js$|^jquery[-.]\d|'
    r'^bootstrap(\.bundle)?\.(css|js)$|^vite-env\.d\.ts$|^next-env\.d\.ts$)', re.I)
OID = re.compile(rb'[0-9a-f]{40}')


def language(path):
    parts = path.split('/')
    name = parts[-1]
    folders = {part.lower() for part in parts[:-1]}
    if folders & SKIP_DIRS or GENERATED.search(name):
        return None
    if folders & {'assets', 'chunks', 'static'} and re.search(r'[-.][\w-]{8,}\.(js|css)$', name):
        return None
    if name.lower() in {'go.mod', 'go.sum', 'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml'}:
        return None
    # Prefer special filenames, then the longest recognized suffix.
    if '=' + name in RULES:
        return RULES['=' + name]
    for dot in re.finditer(r'\.', name):
        suffix = name[dot.start():]
        result = RULES.get(suffix) or RULES.get(suffix.lower())
        if result:
            return result
    return None


def git(repo, *args, data=None, token=None):
    # Never interpolate a remote, commit, filename or credential in a shell.
    env = os.environ.copy()
    for key in ('LANGUAGE_READ_TOKEN', 'GH_TOKEN', 'GITHUB_TOKEN'):
        env.pop(key, None)
    env.update(GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_LITERAL_PATHSPECS='1', GIT_LFS_SKIP_SMUDGE='1')
    if token:
        # Only the runner's temporary Git process sees this value. The clone
        # URL and the on-disk Git config never contain credentials.
        auth = base64.b64encode(('x-access-token:' + token).encode()).decode()
        env.update(GIT_CONFIG_COUNT='1',
                   GIT_CONFIG_KEY_0='http.https://github.com/.extraheader',
                   GIT_CONFIG_VALUE_0='Authorization: Basic ' + auth,
                   GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    cmd = ['git', '-c', 'http.followRedirects=false', '-c', 'protocol.allow=never',
           '-c', 'protocol.https.allow=always', '-c', 'core.hooksPath=' + os.devnull, *args]
    return subprocess.run(cmd, cwd=repo, input=data, stdout=subprocess.PIPE, env=env,
                          stderr=subprocess.DEVNULL, check=True, timeout=180).stdout


def authors(repo, token=None):
    """Use raw author addresses, never a display name, committer or mailmap."""
    records = git(repo, 'log', '--branches', '--no-merges', '--format=%H%x00%ae', token=token)
    result = {}
    for record in records.splitlines():
        sha, email = record.split(b'\0', 1)
        if not OID.fullmatch(sha):
            raise ValueError('Invalid Git object ID')
        if email.strip():
            result[sha] = email.strip().lower()
    return result


def changes(raw):
    chunks = iter(raw.removesuffix(b'\0').split(b'\0')) if raw else iter(())
    for header in chunks:
        oldmode, mode, old, new, kind = header.split()
        if kind.startswith((b'R', b'C')):
            next(chunks)
        path = os.fsdecode(next(chunks))
        yield path, old if oldmode.startswith(b':100') else None, new if mode.startswith(b'100') else None


def candidates(raw):
    """Read NUL-delimited raw records, avoiding downloads of datasets and assets."""
    objects = defaultdict(set)
    for path, old, new in changes(raw):
        if not language(path):
            continue
        # Include deleted files as rename sources. Ignore symlinks and submodules.
        for sha in (old, new):
            if sha:
                if not OID.fullmatch(sha):
                    raise ValueError('Invalid blob ID')
                objects[path].add(sha)
    # JSDoc copies source into HTML and includes its own scripts and themes.
    # Do not discard every docs/ directory: some contain hand-written websites.
    generated_docs = {
        p.rpartition('/')[0] for p in objects if p.endswith('.js.html')
        and p.rpartition('/')[0] + '/scripts/linenumber.js' in objects
    }
    paths = {p for p in objects if not any(p.startswith(d + '/') for d in generated_docs)}
    return paths, {oid for p in paths for oid in objects[p]}


def notebook(data):
    """Extract code as inert text. Ignore output, metadata diffs and markdown."""
    try:
        doc = json.loads(data)
    except (ValueError, UnicodeError):
        return 'Jupyter Notebook', []
    metadata = doc.get('metadata', {})
    name = (metadata.get('language_info', {}).get('name') or
            metadata.get('kernelspec', {}).get('language') or '').lower()
    if name in ('python2', 'python3'):
        name = 'python'
    kind = next((k for k in LANGUAGES if k.lower() == name), 'Jupyter Notebook')
    lines = []
    for cell in doc.get('cells', []):
        if cell.get('cell_type') == 'code':
            lines.extend(''.join(cell.get('source', '')).splitlines())
    return kind, lines


def additions(numstat):
    """Read Git's actual addition counts. Binary changes have '-' in both fields."""
    result = Counter()
    chunks = iter(numstat.removesuffix(b'\0').split(b'\0')) if numstat else iter(())
    for record in chunks:
        added, removed, name = record.split(b'\t', 2)
        if not name:  # rename in -z output
            next(chunks)
            name = next(chunks)
        if added in (b'-', b'0'):
            continue
        kind = language(os.fsdecode(name))
        if kind:
            result[kind] += int(added)
    return result


def batches(paths, budget=20000 if os.name == 'nt' else 96000):
    """Bound argv length even for unusually large histories."""
    group, size = [], 0
    for p in sorted(paths):
        length = len(os.fsencode(p)) + 3
        if group and size + length > budget:
            yield group
            group, size = [], 0
        group.append(p)
        size += length
    if group:
        yield group


def count(repo, commits, token=None, partial=False):
    if not commits:
        return Counter()
    if not all(OID.fullmatch(sha) for sha in commits):
        raise ValueError('Invalid commit selector')
    data = b'\n'.join(sorted(commits)) + b'\n'
    base = ('diff-tree', '--stdin', '--root', '-r', '-z', '--no-commit-id',
            '--no-ext-diff', '--no-textconv', '--ignore-submodules=all')
    raw = git(repo, *base, '--no-renames', '--raw', '--no-abbrev', data=data, token=token)
    paths, objects = candidates(raw)
    if partial:
        # A blobless clone has commit and tree metadata. Get only the source
        # revisions needed by the selected commits, in a few batched requests.
        targets = sorted(objects)
        for i in range(0, len(targets), 512):
            git(repo, 'fetch', '--quiet', '--no-tags', '--no-write-fetch-head',
                '--no-recurse-submodules', '--filter=blob:none', '--stdin', 'origin',
                data=b'\n'.join(targets[i:i+512]) + b'\n', token=token)
    @lru_cache(maxsize=8)
    def read_cells(oid):
        if not OID.fullmatch(oid):
            raise ValueError('Invalid notebook object ID')
        return notebook(git(repo, 'cat-file', 'blob', oid.decode(), token=token))

    result = Counter()
    notebooks = {p for p in paths if language(p) == 'Jupyter Notebook'}
    for group in batches(notebooks):
        revisions = git(repo, *base, '--raw', '--no-abbrev', '--find-renames', '--', *group,
                        data=data, token=token)
        for _, old, new in changes(revisions):
            if not new or old == new:
                continue
            before = read_cells(old)[1] if old else []
            kind, after = read_cells(new)
            if before == after:
                continue
            changeset = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
            added = sum(j2-j1 for tag, _, _, j1, j2 in changeset if tag in ('insert', 'replace'))
            if added:
                result[kind] += added
    for group in batches(paths - notebooks):
        output = git(repo, *base, '--numstat', '--find-renames', '--', *group,
                     data=data, token=token)
        result.update(additions(output))
    return result
