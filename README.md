<h1 align="center" style="font-family: 'Times New Roman', Georgia, serif; font-variant: small-caps; font-weight: 600; letter-spacing: 0.02em;">On Computable Numbers,<br>with an Application to the Entscheidungsproblem</h1>

<p align="center" style="font-family: 'Times New Roman', Georgia, serif;"><em>by A. M. Turing</em> &nbsp;·&nbsp; [Received 28 May 1936 — Read 12 November 1936]</p>

`turing_machine` is an interpreter for the *m-configuration / m-function* notation Alan Turing
introduced in this 1936 paper (§§1–7).

A machine's state is a **term** such as `f(ℭ, 𝔅, α)`, and execution is Turing's
"repeated substitution": find the table for the term's head, bind its parameters, match
the scanned symbol, run the operations, and rewrite the state to the (substituted) final
m-configuration. The full §4 standard m-function library ships built in.

The notation follows the paper's glyphs: **Fraktur capitals** (`ℭ`, `𝔅`, `𝔄`) are
m-configuration variables and **Greek small letters** (`α`, `β`, …) are symbol variables.
Plain ASCII (`C`, `B`, `alpha`) is accepted too — these tokens live in DSL strings, so the
glyphs are safe (no Python-identifier normalisation).

## Command line

The `turing` CLI (also runnable as `python -m turing`) wraps the library. A *machine module*
exposes `M` (a `Program`) and `START`; `examples/` ships several.

```bash
uv run turing --help

# run a machine and print the sequence it computes
uv run python -m turing run examples.machine_ii --figures 15        # 001011011101111
uv run python -m turing run examples.machine_i  --figures 10        # 0101010101

# watch it work, step by step (tape window + m-configuration each step)
uv run python -m turing run examples.machine_i --figures 4 --trace

# §5: Standard Description and Description Number
uv run python -m turing encode examples.machine_i --dn              # 31332531173113353111731113322531111731111335317

# expand the m-functions away into the ground "complete table"
uv run python -m turing expand examples.machine_ii

# list the built-in standard m-functions
uv run python -m turing library
```

> On Windows, prefix commands that print the marker `ə` (e.g. `--trace`) with `PYTHONUTF8=1`.

## Python API

Build a machine with the fluent builder and run it:

```python
from turing_machine import Machine, Program, Tape, m_function

# Machine I (§3): prints 0, _, 1, _, … → 0101…
machine_i = Program(
    m_function('q1').when_blank().write('0').right().goto('q2'),
    m_function('q2').when_blank().erase().right().goto('q3'),
    m_function('q3').when_blank().write('1').right().goto('q4'),
    m_function('q4').when_blank().erase().right().goto('q1'),
)
# the program and the tape are injected into the interpreter
print(Machine(machine_i, start='q1', tape=Tape.blank()).run(figures=10))   # 0101010101
```

Compose the standard m-function library over a prepared tape (figures on even squares,
markers on the odd ones):

```python
from turing_machine import Machine, Tape, SCHWA
from turing_machine.stdlib import library

tape = Tape.of(SCHWA, 'a', 'x', 'b').head_at(3)        # find the leftmost 'x'
machine = Machine(library(), start='f(halt, missing, x)', tape=tape)
while machine.config.name != 'halt':
    machine.step()
print(machine.tape.head)                                # 2
```

Write the same machine in Turing's own glyphs — Fraktur m-config variables, Greek symbol
variables (see `examples/glyph_alternating.py`):

```python
from turing_machine import Machine, Program, Tape, alias, m_function

glyphs = Program(
    m_function('emit', 'ℭ', 'β').always().write('β').right().goto('ℭ'),
    m_function('skip', 'ℭ').always().right().goto('ℭ'),
    alias('a', body='emit(b, 0)'),
    alias('b', body='skip(c)'),
    alias('c', body='emit(d, 1)'),
    alias('d', body='skip(a)'),
)
print(Machine(glyphs, start='a', tape=Tape.blank()).run(figures=10))       # 0101010101
```

Encode a machine to its Description Number (§5):

```python
from examples.machine_i import M, START
from turing_machine.encode import dn

print(dn(M, START))   # 31332531173113353111731113322531111731111335317
```

See `examples/` for the runnable machines and [`build-this.md`](build-this.md) to build the
wheel.

## License

MIT — see [`LICENSE`](LICENSE).

Much of the code was written in collaboration with Claude, by Anthropic, but the design is mine.
