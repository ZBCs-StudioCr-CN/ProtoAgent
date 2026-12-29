"""Shared local compiler transport for the player and legacy Studio projects."""
import subprocess

from .model import ROOT


def run_compiler(mode, payload, folder=None):
    command = ['node', 'studio/compile.mjs', mode]
    if folder is not None:
        command.append(str(folder.resolve()))
    result = subprocess.run(command, cwd=ROOT, input=payload, encoding='utf-8',
                            capture_output=True, timeout=30 if mode=='component' else 120)
    if result.returncode:
        raise ValueError(result.stderr[:1600])
    return result.stdout
