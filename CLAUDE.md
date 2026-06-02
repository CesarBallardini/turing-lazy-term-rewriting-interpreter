# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`turing_machine` is an interpreter for Alan Turing's 1936 *m-configuration / m-function* notation
("On Computable Numbers", §§1–7). A machine's **state is a term** (e.g. `f(ℭ, 𝔅, α)`, or
`f(C, B, alpha)` in ASCII), and execution is Turing's "repeated substitution". The companion
`turing` package is the command-line front end. The paper itself is in
`Turing_Paper_1936.pdf` (a scanned PDF with an OCR text layer — extract with `pdftotext`).

## Commands

Everything runs through **uv** (Python 3.14, pinned in `.python-version`). No runtime deps;
dev tools are in the `dev` dependency group.

```bash
uv sync                       # create the venv and install dev tools
uv run pytest                 # full test suite
uv run pytest tests/test_stdlib.py::test_f_finds_leftmost_alpha   # a single test
uv run pytest -k cpe          # BDD scenarios become test fns; filter by keyword
uv run ruff check . && uv run ruff format --check .
uv run pyright                # type checker 1 (must pass)
uv run pyrefly check          # type checker 2 (must pass — catches different things)
uv run lint-imports           # import-linter: enforces the layered architecture
uv run pytest -m "not build"  # skip the slow wheel-build test (tests/test_build.py)

# the `turing` CLI (also `uv run turing ...`); see its sub-commands with --help
uv run python -m turing run examples.machine_ii --figures 15 [--trace]
uv run python -m turing encode examples.machine_i --dn      # §5 Description Number
uv run python -m turing expand examples.machine_ii          # ground complete table
uv run python -m turing library                             # list standard m-functions

uv build                      # build the wheel (bundles turing_machine + turing); see build-this.md
```

**Windows note:** the tape uses the schwa marker `ə`, which crashes the default cp1252
console on `print`. Prefix commands that print tape contents with `PYTHONUTF8=1`. Do **not**
pipe `--trace` output through `head`/`tail` — the closed pipe (SIGPIPE) makes Python's
`print` hang on Windows; redirect to a file instead.

The "all green" gate is: ruff + ruff format + pyright + pyrefly + lint-imports + pytest.

## Tooling config lives in dedicated files

Per project convention, each tool is configured in its **own file**, never embedded in
`pyproject.toml`: `ruff.toml`, `pyrightconfig.json`, `pyrefly.toml`, `.importlinter`. (Only
pytest config sits in `pyproject.toml`.) If asked to change tool settings, edit those files.
Code style is single-quote, line-length 119, fully type-annotated; `cr` is the one §4
m-function deliberately not shipped (see `stdlib.py` docstring).

## Architecture (ports + constructor DI; the dependency rule is enforced)

`.importlinter` enforces this layering top→bottom (a layer may only import lower ones):

```
encode → expand → machine → {table, tape} → {terms, ports} → symbols
```

`stdlib` sits at the `table` layer (a `forbidden` contract stops it importing the engine).
The engine depends on **ports, not concretions**: `ports.py` defines `TapePort` (the full
tape interface) and its narrow write side `TapeOps` (what `Operation`s use); `table.ProgramPort`
is the `lookup` the engine needs; `machine.Interpreter` is the application **input port**.
`Machine` takes its collaborators by **constructor injection** —
`Machine(program: ProgramPort, start, tape: TapePort)`, tape **required**; the engine
constructs no concrete adapter and does not import `Tape`. `Tape` is the `TapePort` adapter
(`class Tape(TapePort)`); `Program` conforms to `ProgramPort` structurally.

The repo ships **two importable packages bundled in one wheel** (`pyproject.toml` lists both
under `[tool.uv.build-backend] module-name`): the `turing_machine` library and the **`turing`**
package — the command-line edge (`turing/cli.py` + `turing/__main__.py` for `python -m turing`).
The CLI depends on the `Interpreter` port and wires `Machine` in as the default `build` factory,
so an alternative interpreter can be injected.

Read these together to understand the system — the behaviour is not local to one file:

- **`terms.py`** is the core. A configuration is a ground `MApp`. The parser classifies bare
  tokens by convention (`symbols.py`): a **symbol variable** is a Greek name (`alpha`, …) or
  a Greek glyph (`α`–`ω`); an **m-config _variable_** (a skeleton-table placeholder) is any
  upper-case-initial token — an ASCII capital (`C`) or a **capital** Fraktur letter
  (`ℭ`, `𝔅`), both of which `str.isupper()` accepts; anything else → `Atom`. Concrete
  **m-config names** are the lower-case tokens (lower-case Latin `f`/`q`, or lower-case
  Fraktur `𝔣`/`𝔮`) — they aren't matched by a predicate, they're just term heads / atoms.
  (The standard library is written in the glyphs; ASCII also works. These are DSL *strings*,
  not Python identifiers, so no NFKC folding applies.) An `Atom`'s
  real kind (a 0-ary m-config *or* a literal symbol) is **only resolved
  when bound to a formal parameter** — `bind_params` uses the parameter's kind to decide
  (`is_symbol_var` / `is_m_config_var`). This is why no symbol/m-config namespace table is
  needed, and why table names must not collide with tape symbols.

- **`table.py`** holds the fluent builder (`m_function(name, *params)` opens a `Table`;
  `alias(name, *params, body=...)` defines an `Alias`) and the two abstractions the engine
  programs against: `Matcher` and `Operation` `Protocol`s (so new kinds need no engine change).
  Crucially there are **two entry kinds** in a `Program`, both keyed by `(name, arity)`:
  - `Table` — *tabular*, has rows that match the scanned symbol and act on the tape.
  - `Alias` — *definitional*, rewrites to another term with **no tape action** (Turing's
    abbreviations, e.g. `e(B,α) = e(e(B,α),B,α)`). Most of the §4 library is aliases.
  Arity-keying lets Turing's overloads coexist (`e/3` vs `e/2`, several `ce`/`cp`/`cpe`).

- **`machine.py`** — `resolve_and_select` first rewrites the state through aliases until the
  head is a `Table`, then picks the first matching row. The engine applies that row's ops to
  the tape; `expand` reuses the *same* function statically. A figure (`0`/`1`) is collected
  into the output the instant it is printed (Turing's definition). Machines computing
  infinite sequences never halt, so `run` is bounded by `figures=` and/or `max_steps=`;
  an undefined configuration raises `Stuck`.

- **`stdlib.py`** — `library()` returns the §4 functions. The library assumes Turing's
  **alternate-square layout**: figures on even squares, markers on the interleaving odd
  squares. This is load-bearing — e.g. `f` detects end-of-tape via *two consecutive blanks*,
  so a marker erased mid-tape must not create a two-blank gap. `SCHWA` (`ə`) marks the left
  end; `f` scans left over *everything* (it has an explicit blank-skipping row) until it hits
  `ə`, then scans right.

- **`expand.py`** — `normalize` splits multi-op rows into single standard instructions
  (≤1 print/erase + ≤1 move) using auxiliary m-configs; `complete_table` BFS-expands the
  reachable ground configs into one concrete instruction per matched symbol; `to_program`
  turns that back into a runnable flat machine (used to prove expansion ≡ lazy execution).

- **`encode.py`** — §5 Standard Description and Description Number. Machine I's D.N. is
  asserted to equal the paper's integer; this is the strongest correctness anchor.

## Conventions for adding machines and tests

- An **example machine module** (see `examples/`) exposes `M` (a `Program`) and `START` (the
  initial m-config string), optionally `TAPE`. The CLI and BDD tests load it by that contract.
- **Acceptance tests are BDD**: Gherkin `.feature` files in `tests/features/` are all bound
  by `scenarios('features')` in `tests/test_acceptance.py`, which therefore must contain a
  step definition for every scenario in that directory. The library scenarios use a tape DSL
  (`"ə . 1 x"` — space-separated squares, `.` = blank).
- When changing the standard library, the regression anchors are `tests/test_stdlib.py`
  (per-function harnesses on alternate-square tapes) and the example-machine outputs — get
  these green rather than reasoning about the tables in isolation.
