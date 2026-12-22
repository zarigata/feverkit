#!/usr/bin/env python3
"""FeverKit's opt-in, project-local OpenCode installer and source downloader."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import feverkit

ROOT = Path(__file__).resolve().parents[1]
RENTLESS = 'https://github.com/zarigata/rentless-super.git'
# A deliberately small default set, not an arbitrary ranking of every catalog item.
DEFAULTS = {
    'core': ['superpowers', 'ponytail', 'graphify', 'gitleaks'],
    'fullstack': ['playwright-mcp', 'unslop'],
    'ai-agents': ['context7', 'promptfoo', 'omniroute'],
    'game': ['gltf-validator'],
    'devops': ['trivy', 'semgrep'],
    'saas': ['semgrep', 'playwright-mcp', 'gitleaks'],
    'robotics': [],
    'marketing': ['remotion', 'ffmpeg'],
    'career': ['ai-job-search'],
}


def safe(project, relative):
    path = project / relative
    feverkit.ensure_inside(project, path)
    return path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def git(args, cwd, timeout=180):
    return subprocess.run(['git', '-c', 'core.hooksPath=/dev/null',
                           '-c', 'protocol.file.allow=never', *args],
                          cwd=cwd, check=True, capture_output=True, text=True,
                          timeout=timeout).stdout.strip()


def checkout(project, url, relative, refresh=False):
    dest = safe(project, relative)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        args = ['clone']
        if not refresh:
            args += ['--depth=1']
        git([*args, '--', url, str(dest)], project)
        status = 'downloaded'
    else:
        if git(['rev-parse', '--show-toplevel'], dest) != str(dest.resolve()):
            raise ValueError(f'Not a standalone Git checkout: {relative}')
        if git(['remote', 'get-url', 'origin'], dest) != url:
            raise ValueError(f'Unexpected origin: {relative}')
        if git(['status', '--porcelain'], dest):
            raise ValueError(f'Checkout has local edits: {relative}')
        if refresh:
            fetch = ['fetch']
            if git(['rev-parse', '--is-shallow-repository'], dest) == 'true':
                fetch += ['--unshallow']
            git([*fetch, 'origin', 'main'], dest)
            git(['merge', '--ff-only', 'FETCH_HEAD'], dest)
            if git(['rev-parse', 'HEAD'], dest) != git(['rev-parse', 'FETCH_HEAD'], dest):
                raise ValueError(f'Checkout is ahead of remote: {relative}')
            status = 'refreshed'
        else:
            status = 'already downloaded'
    return {'status': status, 'path': relative, 'url': url,
            'commit': git(['rev-parse', 'HEAD'], dest)}


def choose(project, plan, policy, extra=()):
    _, catalog = feverkit.manifests()
    entries = {t['id']: t for t in catalog}
    profiles = plan['profiles']
    if policy == 'all':
        names = [i for i in plan['external_tools'] if entries[i]['delivery'] != 'reference']
    elif policy == 'recommended':
        names = [i for p in profiles for i in DEFAULTS.get(p, [])]
        if 'fullstack' in profiles:
            if any((project / x).exists() for x in ('pyproject.toml', 'requirements.txt', 'manage.py')):
                names.append('ruff')
            if (project / 'package.json').exists():
                names.append('biome')
        if 'game' in profiles and (project / 'project.godot').is_file():
            names += ['godot-mcp-toolkit', 'gut', 'gdscript-toolkit', 'blender-mcp']
        if 'game' in profiles and (project / 'package.json').exists():
            names += ['opengame']
    else:
        names = []
    names += list(extra)
    unknown = set(names) - entries.keys()
    if unknown:
        raise ValueError('Unknown catalog IDs: ' + ', '.join(sorted(unknown)))
    return [entries[i] for i in dict.fromkeys(names)]


def native_files(plan, project):
    files = {}
    for skill in plan['skills']:
        name = 'feverkit-' + skill
        files[f'.opencode/skills/{name}/SKILL.md'] = (ROOT / '.claude/skills' / skill / 'SKILL.md').read_bytes()
    for agent in plan['agents']:
        name = 'feverkit-' + agent
        source = (ROOT / '.claude/agents' / (agent + '.md')).read_text(encoding='utf-8')
        if not source.startswith('---\n'):
            raise ValueError(f'Invalid agent frontmatter: {name}')
        # Portable Claude agent metadata plus OpenCode's explicit subagent mode.
        files[f'.opencode/agents/{name}.md'] = source.replace('---\n', '---\nmode: subagent\n', 1).encode()
    for rel in ('agents/feverkit-setup.md', 'commands/feverkit.md', 'commands/genesis.md'):
        files['.opencode/' + rel] = (ROOT / 'opencode' / rel).read_bytes()
    if 'game' in plan['profiles'] and (project / 'project.godot').is_file():
        # Bundle first-party observer sources locally; no runtime or project.godot modification.
        for rel in ('README.md', 'server.py', 'observer.gd'):
            files['.feverkit/gameforge/observer/' + rel] = (ROOT / 'plugins/gameforge/observer' / rel).read_bytes()
        files['.feverkit/gameforge/scripts/generate_glb.py'] = (ROOT / 'plugins/gameforge/scripts/generate_glb.py').read_bytes()
    if 'core' in plan['profiles']:
        for rel in ('tools/genesis.py', 'prompts/genesis.json', 'examples/genesis-project.json', 'docs/recipes/genesis.md'):
            files['.feverkit/genesis/' + rel] = (ROOT / rel).read_bytes()
    if 'marketing' in plan['profiles']:
        for rel in ('tools/feverfilm.py', 'examples/feverfilm-storyboard.json', 'docs/recipes/feverfilm.md'):
            files['.feverkit/feverfilm/' + rel] = (ROOT / rel).read_bytes()
    return files


def install_native(project, files):
    receipt = safe(project, '.feverkit/opencode-files.json')
    prior = feverkit.read_json(receipt) if receipt.exists() else {}
    result = {}
    for rel, data in files.items():
        path = safe(project, rel)
        if path.exists() and path.read_bytes() != data and prior.get(rel) != sha(path.read_bytes()):
            raise ValueError(f'Preserving customized or unowned file: {rel}; move it first')
    # Keep previously installed files in receipt when switching profiles; never delete custom files.
    for rel, data in files.items():
        path = safe(project, rel)
        if path.exists() and path.read_bytes() == data:
            result[rel] = 'unchanged'
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            result[rel] = 'installed'
        prior[rel] = sha(data)
    atomic_json(receipt, prior)
    return result


def exclude_cache(project):
    if not shutil.which('git'):
        return
    result = subprocess.run(['git', 'rev-parse', '--git-path', 'info/exclude'], cwd=project,
                            capture_output=True, text=True)
    if result.returncode:
        return
    path = Path(result.stdout.strip())
    if not path.is_absolute():
        path = project / path
    if not path.resolve().is_relative_to(project.resolve()):
        return
    old = path.read_text(encoding='utf-8') if path.exists() else ''
    missing = [p for p in ('/.feverkit/', '/.rentless/') if p not in old.splitlines()]
    if missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a', encoding='utf-8') as f:
            f.write('\n' + '\n'.join(missing) + '\n')


def execute(project, profile, policy, extra, yes, no_rentless):
    plan = feverkit.make_plan(project, profile)
    selected = choose(project, plan, policy, extra)
    files = native_files(plan, project)
    config = {'schema_version': 1, 'project': str(project), 'profiles': plan['profiles'],
              'skills': plan['skills'], 'agents': plan['agents'],
              'download_policy': policy, 'downloads': [t['id'] for t in selected],
              'native_paths': list(files), 'rentless': not no_rentless}
    print(json.dumps(config, indent=2), flush=True)
    if not yes:
        print('PREVIEW ONLY. Add --yes to install project-scoped files and download selected repositories.')
        return 0
    if (selected or not no_rentless) and not shutil.which('git'):
        raise ValueError('Git is required to download tool sources or Rentless')
    for path in ('.feverkit/opencode-plan.json', '.feverkit/opencode-receipt.json'):
        safe(project, path)
    installed = install_native(project, files)
    exclude_cache(project)
    atomic_json(safe(project, '.feverkit/opencode-plan.json'), config)
    receipt = {'plan': config, 'native_files': installed, 'vendor': {}, 'rentless': None}
    failed = False
    if not no_rentless:
        try:
            relative = '.feverkit/sources/rentless-super'
            receipt['rentless'] = checkout(project, RENTLESS, relative, refresh=True)
            source = safe(project, relative)
            subprocess.run([sys.executable, str(source / 'tools/rentless.py'), 'install',
                            '--project', str(project)], cwd=project, check=True, timeout=120)
            receipt['rentless']['status'] = 'installed'
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            failed = True
            receipt['rentless'] = {'status': 'failed', 'error': str(exc),
                                   'note': 'Private repository requires GitHub access and a configured Git credential helper.'}
    for tool in selected:
        ident = tool['id']
        try:
            receipt['vendor'][ident] = checkout(project, tool['url'], '.feverkit/vendor/' + ident)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            failed = True
            receipt['vendor'][ident] = {'status': 'failed', 'error': str(exc)}
    atomic_json(safe(project, '.feverkit/opencode-receipt.json'), receipt)
    print(json.dumps(receipt, indent=2))
    print('Native skills/agents installed; vendor repositories are downloaded sources, not activated software.')
    return 2 if failed else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', default='.')
    p.add_argument('--profile', default='auto', help='auto or comma-separated FeverKit profiles')
    p.add_argument('--download', choices=['recommended', 'all', 'none'], default='recommended')
    p.add_argument('--tool', action='append', default=[], help='Additional explicit catalog ID')
    p.add_argument('--yes', action='store_true', help='Approve local writes, downloads and first-party Rentless installation')
    p.add_argument('--no-rentless', action='store_true', help='Skip private Rentless source and installation')
    a = p.parse_args(argv)
    project = Path(a.project).resolve()
    try:
        if not project.is_dir():
            raise ValueError('Target project must exist')
        feverkit.validate()
        return execute(project, a.profile, a.download, a.tool, a.yes, a.no_rentless)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
