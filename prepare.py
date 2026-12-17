#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Materialize source only. Never run upstream hooks or touch a device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / 'sources.json').read_text())


def git(repo, *args, data=None):
    return sp.check_output(['git', '--git-dir', str(repo), '-c', 'core.autocrlf=false',
                            '-c', 'core.hooksPath=/dev/null', *args], input=data)


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def import_donor(repo, donor):
    rows = (HERE / 'common/donor.tsv').read_text().splitlines()
    objects = git(donor, 'ls-tree', '-r', LOCK['donor'][1]).decode().splitlines()
    paths = {line.split('\t', 1)[1]: line.split()[2] for line in objects}
    index = []
    for row in rows:
        sha, name = row.split('\t')
        require(paths.get(name) == sha, f'donor mismatch: {name}')
        blob = git(donor, 'cat-file', 'blob', sha)
        require(git(repo, 'hash-object', '-w', '--stdin', data=blob).decode().strip() == sha,
                f'object mismatch: {name}')
        index.append(f'100644 {sha}\t{name}\n')
    git(repo, 'update-index', '--index-info', data=''.join(index).encode())


def assemble(out, tmp, cache, verify_only):
    repos = {}
    for name, (url, rev, *expected) in LOCK.items():
        repo = tmp / (name + '.git')
        sp.run(['git', 'init', '--bare', '-q', str(repo)], check=True)
        repos[name] = repo
        if cache:
            objects = (cache / (name + '.git') / 'objects').resolve(strict=True)
            (repo / 'objects/info/alternates').write_text(str(objects) + '\n')
        else:
            git(repo, 'fetch', '--depth=1', '--no-tags', url, rev)
        require(git(repo, 'rev-parse', '--verify', rev + '^{commit}').decode().strip() == rev, name)
        if name == 'donor':
            continue
        git(repo, 'read-tree', rev)
        if name == 'common':
            import_donor(repo, repos['donor'])
        patches = sorted((HERE / name / 'patches').glob('*.patch'))
        for patch in patches:
            git(repo, 'apply', '--cached', '--whitespace=nowarn', str(patch))
        got = git(repo, 'write-tree').decode().strip()
        require([got] == expected, f'{name}: unexpected tree {got}')
        print(name, len(patches), got, flush=True)
        if not verify_only:
            (out / name).mkdir()
            git(repo, '--work-tree=' + str(out / name), 'checkout-index', '--all')
    if not verify_only:
        shutil.copytree(HERE / 'workspace', out, dirs_exist_ok=True)
        for file in out.rglob('*'):
            if file.is_symlink():
                require(file.resolve().is_relative_to(out), f'external link: {file}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory on a Linux filesystem')
    parser.add_argument('--cache', type=Path, help='read local NAME.git object stores only')
    parser.add_argument('--verify-only', action='store_true', help='omit source checkout')
    args = parser.parse_args()
    for name in ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE', 'GIT_OBJECT_DIRECTORY',
                 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_COMMON_DIR'):
        os.environ.pop(name, None)
    os.environ.update(GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1',
                      GIT_ALLOW_PROTOCOL='file' if args.cache else 'https')
    for line in (HERE / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name)
    out = args.output.resolve()
    require(not out.exists() and not args.output.is_symlink(), 'choose a new output path')
    if not args.verify_only:
        out.mkdir()
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        assemble(out, Path(tmp), args.cache, args.verify_only)


if __name__ == '__main__':
    main()
