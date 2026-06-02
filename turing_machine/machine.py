"""The interpreter: lazy term rewriting over a program of tables and aliases.

Each tape-acting step (1) resolves aliases until the state's head is a tabular table,
(2) binds the table's parameters to the configuration's arguments, (3) matches the scanned
symbol against the rows in order, (4) runs the matched row's operations, and (5) rewrites
the state to the substituted ``goto`` term -- Turing's "repeated substitution" made literal.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from .ports import TapePort
from .symbols import Symbol
from .table import ProgramPort, Row, Table
from .terms import Bindings, MApp, as_config, bind_params, format_term, parse_term, substitute


FIGURES = ('0', '1')
"""Symbols of the first kind: the ones that make up the computed sequence."""

_ALIAS_LIMIT = 100_000


class Stuck(Exception):
    """Raised when no row matches the scanned symbol (a circular / undefined machine)."""


@dataclass(frozen=True, slots=True)
class Selection:
    """The tabular row chosen for a (resolved configuration, scanned symbol)."""

    config: MApp
    table: Table
    row_index: int
    row: Row
    env: Bindings


def resolve_and_select(program: ProgramPort, config: MApp, scanned: Symbol | None) -> Selection | None:
    """Resolve aliases from ``config`` then pick the first row matching ``scanned``.

    Pure: it touches no tape, so both the engine and :mod:`turing_machine.expand` rely on it.
    Returns ``None`` when no row matches; raises :class:`Stuck` on alias non-termination
    and :class:`KeyError` for an unknown m-function.
    """
    cfg = config
    table: Table | None = None
    for _ in range(_ALIAS_LIMIT):
        entry = program.lookup(cfg.name, len(cfg.args))
        if isinstance(entry, Table):
            table = entry
            break
        cfg = as_config(substitute(entry.body, bind_params(entry.params, cfg.args)))
    if table is None:
        raise Stuck(f'alias expansion did not terminate at {format_term(config)}')
    env = bind_params(table.params, cfg.args)
    for index, row in enumerate(table.rows):
        extra = row.matcher.match(scanned, env)
        if extra is not None:
            return Selection(cfg, table, index, row, env.with_symbols(extra))
    return None


@dataclass(frozen=True, slots=True)
class Step:
    """A record of one executed tape-acting step, for tracing."""

    n: int
    config: MApp
    head: int
    scanned: Symbol | None
    row_index: int
    printed: tuple[Symbol, ...]

    @property
    def state(self) -> str:
        """The configuration rendered as a term."""
        return format_term(self.config)


class Interpreter(Protocol):
    """The input port: what a driving adapter (e.g. the CLI) needs from the engine."""

    config: MApp
    tape: TapePort
    output: list[Symbol]
    steps: int

    @property
    def state(self) -> str: ...
    def step(self) -> Step: ...
    def run(
        self, *, figures: int | None = ..., max_steps: int = ..., on_step: Callable[[Step], None] | None = ...
    ) -> str: ...


class Machine:
    """A Turing machine: a program, a tape, and a current configuration term.

    Collaborators are injected: ``program`` (a :class:`~turing_machine.table.ProgramPort`)
    and ``tape`` (a :class:`~turing_machine.ports.TapePort`). The engine constructs no
    concrete adapter itself. Implements the :class:`Interpreter` input port.
    """

    def __init__(self, program: ProgramPort, start: str, tape: TapePort) -> None:
        self.program: ProgramPort = program
        self.tape: TapePort = tape
        self.config: MApp = as_config(parse_term(start))
        self.output: list[Symbol] = []
        self.steps = 0

    # ---------------------------------------------------------------------------- step
    def step(self) -> Step:
        """Execute one tape-acting step and return a record of it."""
        scanned = self.tape.read()
        head = self.tape.head
        try:
            selection = resolve_and_select(self.program, self.config, scanned)
        except KeyError as exc:
            raise Stuck(str(exc)) from None
        if selection is None:
            raise Stuck(f'no instruction for {self.state} scanning {scanned!r}')
        printed: list[Symbol] = []
        for op in selection.row.ops:
            symbol = op.apply(self.tape, selection.env)
            if symbol is not None and symbol in FIGURES:
                self.output.append(symbol)
                printed.append(symbol)
        self.config = as_config(substitute(selection.row.goto, selection.env))
        self.steps += 1
        return Step(self.steps, selection.config, head, scanned, selection.row_index, tuple(printed))

    # ----------------------------------------------------------------------------- run
    def run(
        self, *, figures: int | None = None, max_steps: int = 1_000_000, on_step: Callable[[Step], None] | None = None
    ) -> str:
        """Run the machine, returning the computed figure sequence.

        Stops once ``figures`` figures have been produced (if given) or after ``max_steps``
        tape-acting steps. Propagates :class:`Stuck` if the machine has no next move.
        """
        while True:
            if figures is not None and len(self.output) >= figures:
                break
            if self.steps >= max_steps:
                break
            step = self.step()
            if on_step is not None:
                on_step(step)
        return ''.join(self.output[:figures] if figures is not None else self.output)

    @property
    def state(self) -> str:
        """The current configuration rendered as a term."""
        return format_term(self.config)
