"""Build the wheel and verify the installed artifact works in an isolated venv.

These tests shell out to ``uv`` to build a wheel, then create a throw-away virtual
environment, install the wheel into it, and exercise both the library API and the ``turing``
console script. They are marked ``build`` and skipped when ``uv`` is not on PATH.
"""

import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
UV = shutil.which('uv')

pytestmark = [pytest.mark.build, pytest.mark.skipif(UV is None, reason='uv is not on PATH')]

_ENV = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}


def _run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    # Trusted, hard-coded tool invocations (uv / the venv's python), not untrusted input.
    return subprocess.run(  # noqa: S603
        args, cwd=cwd, env=_ENV, capture_output=True, text=True, check=True
    )


def _venv_bin(venv: Path, name: str) -> Path:
    folder = 'Scripts' if os.name == 'nt' else 'bin'
    suffix = '.exe' if os.name == 'nt' else ''
    return venv / folder / f'{name}{suffix}'


@pytest.fixture(scope='module')
def wheel(tmp_path_factory: pytest.TempPathFactory) -> Path:
    assert UV is not None
    out_dir = tmp_path_factory.mktemp('dist')
    _run(UV, 'build', '--wheel', '--out-dir', str(out_dir), cwd=ROOT)
    wheels = list(out_dir.glob('*.whl'))
    assert len(wheels) == 1, f'expected exactly one wheel, got {wheels}'
    return wheels[0]


def test_wheel_bundles_both_packages(wheel: Path) -> None:
    names = set(zipfile.ZipFile(wheel).namelist())
    assert {'turing/__main__.py', 'turing/cli.py'} <= names
    assert {'turing_machine/__init__.py', 'turing_machine/machine.py'} <= names


@pytest.fixture(scope='module')
def installed(wheel: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    assert UV is not None
    venv = tmp_path_factory.mktemp('venv') / 'env'
    _run(UV, 'venv', str(venv))
    _run(UV, 'pip', 'install', '--python', str(_venv_bin(venv, 'python')), str(wheel))
    return venv


def test_installed_library_api_runs(installed: Path) -> None:
    python = _venv_bin(installed, 'python')
    code = (
        'from turing_machine import Machine, Program, Tape, m_function\n'
        'M = Program(\n'
        "    m_function('q1').when_blank().write('0').right().goto('q2'),\n"
        "    m_function('q2').when_blank().erase().right().goto('q1'),\n"
        ')\n'
        "print(Machine(M, start='q1', tape=Tape.blank()).run(figures=6))\n"
    )
    result = _run(str(python), '-c', code)
    assert result.stdout.strip() == '000000'


def test_installed_console_script_and_module(installed: Path) -> None:
    turing = _venv_bin(installed, 'turing')
    assert 'f/3' in _run(str(turing), 'library').stdout

    python = _venv_bin(installed, 'python')
    help_text = _run(str(python), '-m', 'turing', '--help').stdout
    assert 'run' in help_text
    assert 'encode' in help_text
