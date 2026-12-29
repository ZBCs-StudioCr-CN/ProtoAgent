"""Check portable source and optionally produce a Git-independent, reproducible ZIP."""
import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = """
.gitattributes .gitignore README.md ACKNOWLEDGMENTS.md proto.py icons.cjs
package.json package-lock.json mcp.example.json requirements.txt requirements-studio.txt
engine/__init__.py engine/export.py engine/model.py engine/handoff.py engine/vector.py
engine/Prototype.tsx engine/studio.py engine/studio_api.py example/project.json
engine/compiler.py engine/session.py engine/materials.py
engine/delivery.py engine/journeys.py studio/present.tsx
studio/compat/blueprint.json studio/compat/rename.json studio/compat/catalog.mts studio/compat/repository.mts
example/course-notice.json example/course-notice-props.json example/nav-card.json
example/component.json
studio/compat/workspace.tsx studio/compat/workspace.css studio/compat/scenarios.py studio/compile.mjs studio/tsconfig.json
test/test_engine.py test/test_studio.py test/catalog.mjs test/react.cjs tools/release.py
example/add-favorites.json docs/agent.md CONTRIBUTING.md .github/ISSUE_TEMPLATE/bug.yml
.github/ISSUE_TEMPLATE/workflow.yml .github/PULL_REQUEST_TEMPLATE.md
docs/english.md docs/guide.md docs/sketch.md
""".split()
OPTIONAL = """
adapters/__init__.py adapters/__main__.py adapters/axure.py adapters/sketch.py
adapters/figma.py adapters/exchange.py test/test_adapters.py
""".split()
CHECKS = {
    "local path": r"(?i)(?:[a-z]:[\\/]+(?:users|codex|documents and settings)[\\/]|(?<![\w|])/(?:home|Users)/[\w.-]+/)",
    "private key": r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "credential": r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|sk-[A-Za-z0-9_-]{24,})",
    "inline auth": r"https?://[^/\s:@]+:[^/\s@]+@",
    "private endpoint": r"https?://(?:10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)",
}


def collect(core_only=False):
    names = set(SOURCE)
    if not core_only and (ROOT/'adapters').is_dir():
        names.update(OPTIONAL)
    names.update(name for name in ('LICENSE','LICENSE.md','LICENSE.txt') if (ROOT/name).is_file())
    if (ROOT/'.git').exists():
        result = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT)
        visible = {name for name in result.decode('utf-8').split('\0') if name and (ROOT/name).exists()}
        if core_only:
            visible.difference_update(OPTIONAL)
        if names != visible:
            raise ValueError(f'review file list: {sorted(names ^ visible)}')
    files = {}
    for name in sorted(names):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError('missing file or link: '+name)
        if path.suffix == ".png":
            from PIL import Image
            with Image.open(path) as image:
                if image.format != "PNG" or image.text or image.getexif():
                    raise ValueError("review image or metadata: "+name)
                image.load()
            files[name] = path.read_bytes()
            continue
        text = path.read_bytes().decode('utf-8').replace('\r\n','\n')
        for reason, expression in CHECKS.items():
            if re.search(expression,text):
                raise ValueError(f'{name}: {reason}')
        files[name] = text.encode('utf-8')
    lock = json.loads(files['package-lock.json'])
    for key, package in lock['packages'].items():
        if key and (not package.get('resolved','').startswith('https://registry.npmjs.org/')
                    or not package.get('integrity')):
            raise ValueError('review dependency '+key)
    return files


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--zip',type=Path)
    cli.add_argument('--core-only',action='store_true')
    args = cli.parse_args()
    files = collect(args.core_only)
    print(f'{len(files)} source files checked')
    if args.zip:
        args.zip.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(args.zip,'x') as archive:
            for name,data in files.items():
                archive.writestr(zipfile.ZipInfo('ProtoAgent/'+name),data,compress_type=zipfile.ZIP_DEFLATED)
        print('SHA-256',hashlib.sha256(args.zip.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
