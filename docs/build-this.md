# Building the `turing` wheel

This project ships two importable packages from a single distribution
(`turing-machine`): the **`turing_machine`** library and the **`turing`** command-line
interface. Both are bundled into one wheel.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (the build, env, and dependency tool used here).
- Python 3.14 — uv installs/pins it automatically (`.python-version`); run
  `uv python install 3.14` if it is not yet present.

No other build tools are needed: the build backend is `uv_build`, declared in
`pyproject.toml`.

## Build

```bash
uv build              # builds both the source distribution and the wheel into ./dist
uv build --wheel      # wheel only
```

Output lands in `dist/`:

```
dist/turing_machine-0.1.0-py3-none-any.whl
dist/turing_machine-0.1.0.tar.gz
```

The two packages are bundled because `pyproject.toml` lists both modules:

```toml
[tool.uv.build-backend]
module-name = ["turing_machine", "turing"]
module-root = ""
```

Confirm the wheel contains both:

```bash
uv run python -c "import zipfile, glob; print('\n'.join(zipfile.ZipFile(sorted(glob.glob('dist/*.whl'))[-1]).namelist()))"
```

## Install and run

Install the built wheel into any environment:

```bash
uv pip install dist/turing_machine-0.1.0-py3-none-any.whl
```

This exposes the importable packages and the `turing` console script:

```bash
turing --help
turing library
python -m turing run examples.machine_ii --figures 15      # 001011011101111
```

> The `examples.*` modules are **not** part of the wheel; they are run from the project
> tree. Inside an isolated install, drive the library directly instead:
>
> ```bash
> python -c "from turing_machine import Machine, Program, Tape, m_function; \
>   M = Program(m_function('q1').when_blank().write('0').right().goto('q1')); \
>   print(Machine(M, start='q1', tape=Tape.blank()).run(figures=5))"   # 00000
> ```

## Verify the build

The build itself is covered by tests (they build a wheel, install it into a throw-away
venv, and exercise the API + console script):

```bash
uv run pytest tests/test_build.py            # just the build tests
uv run pytest -m build                       # by marker
uv run pytest -m "not build"                 # everything except the (slower) build tests
```

## Clean

```bash
rm -rf dist
```
