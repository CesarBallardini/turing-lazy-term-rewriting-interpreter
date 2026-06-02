"""The fluent table-builder API: matchers, operations, rows, tables, aliases, programs.

The engine programs against the :class:`Matcher` and :class:`Operation` protocols, so new
matcher / operation kinds can be added without touching :mod:`turing_machine.machine` (OCP/DIP).
It depends only on the narrow :class:`TapeOps` interface, never on a concrete tape (ISP),
which also keeps this module from importing its sibling :mod:`turing_machine.tape`.
"""

from dataclasses import dataclass
from typing import Protocol

from .ports import TapeOps
from .symbols import Symbol, is_symbol_var
from .terms import Bindings, Term, parse_term


# ------------------------------------------------------------------------- operations


class Operation(Protocol):
    """A single behaviour in a row's operation sequence."""

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        """Carry out the operation, returning the printed symbol (if any)."""
        ...


@dataclass(frozen=True, slots=True)
class Erase:
    """Blank the scanned square."""

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        tape.erase()
        return None


@dataclass(frozen=True, slots=True)
class Print:
    """Print a symbol; a Greek ``token`` is resolved against the row bindings."""

    token: str

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        symbol = env.symbols[self.token] if is_symbol_var(self.token) else self.token
        tape.write(symbol)
        return symbol


@dataclass(frozen=True, slots=True)
class MoveLeft:
    """Shift the head one square left."""

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        tape.move_left()
        return None


@dataclass(frozen=True, slots=True)
class MoveRight:
    """Shift the head one square right."""

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        tape.move_right()
        return None


@dataclass(frozen=True, slots=True)
class Stay:
    """Leave the head where it is (Turing's 'N')."""

    def apply(self, tape: TapeOps, env: Bindings) -> Symbol | None:
        return None


# --------------------------------------------------------------------------- matchers


class Matcher(Protocol):
    """Decides whether a row applies to the scanned symbol.

    Returns the *fresh* symbol bindings introduced by the match (possibly empty), or
    ``None`` when the row does not apply.
    """

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None: ...


@dataclass(frozen=True, slots=True)
class Literal:
    """Match a specific symbol (a literal, or the value bound to a Greek parameter)."""

    token: str

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        want = env.symbols[self.token] if is_symbol_var(self.token) else self.token
        return {} if scanned == want else None


@dataclass(frozen=True, slots=True)
class Negated:
    """Match any non-blank symbol other than ``token`` (Turing's 'not α')."""

    token: str

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        if scanned is None:
            return None
        want = env.symbols[self.token] if is_symbol_var(self.token) else self.token
        return {} if scanned != want else None


@dataclass(frozen=True, slots=True)
class AnySymbol:
    """Match any non-blank symbol (Turing's 'Any')."""

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        return {} if scanned is not None else None


@dataclass(frozen=True, slots=True)
class BlankSquare:
    """Match a blank square (Turing's 'None')."""

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        return {} if scanned is None else None


@dataclass(frozen=True, slots=True)
class Always:
    """Match any square, blank or not (Turing's empty symbol column)."""

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        return {}


@dataclass(frozen=True, slots=True)
class FreshVar:
    """Match any non-blank symbol and bind it to a fresh Greek variable.

    This is Turing's "the last line stands for the totality of lines obtainable by
    replacing β by any symbol", e.g. ``c1(C): beta -> pe(C, beta)``.
    """

    name: str

    def match(self, scanned: Symbol | None, env: Bindings) -> dict[str, Symbol] | None:
        if scanned is None:
            return None
        return {self.name: scanned}


# ----------------------------------------------------------------------- rows & tables


@dataclass(frozen=True, slots=True)
class Row:
    """One line of a table: a matcher, an operation sequence, and the next state."""

    matcher: Matcher
    ops: tuple[Operation, ...]
    goto: Term


class Table:
    """A tabular m-function built fluently.

    Each ``when*`` opens a row, the operation verbs append to it, and ``goto`` closes it and
    returns the table so the next ``when*`` may follow.
    """

    def __init__(self, name: str, params: tuple[str, ...]) -> None:
        self.name = name
        self.params = params
        self.rows: list[Row] = []
        self._matcher: Matcher | None = None
        self._ops: list[Operation] = []

    @property
    def arity(self) -> int:
        return len(self.params)

    @property
    def key(self) -> tuple[str, int]:
        return (self.name, self.arity)

    # ------------------------------------------------------------------ row openers
    def _begin(self, matcher: Matcher) -> Table:
        if self._matcher is not None:
            raise ValueError(f'row in {self.name!r} not closed with .goto()')
        self._matcher = matcher
        self._ops = []
        return self

    def _symbol_matcher(self, token: str) -> Matcher:
        if is_symbol_var(token) and token not in self.params:
            return FreshVar(token)
        return Literal(token)

    def when(self, token: str) -> Table:
        """Open a row matching ``token`` (a literal symbol or a Greek variable)."""
        return self._begin(self._symbol_matcher(token))

    def when_not(self, token: str) -> Table:
        """Open a row matching any non-blank symbol other than ``token``."""
        return self._begin(Negated(token))

    def when_any(self) -> Table:
        """Open a row matching any non-blank symbol."""
        return self._begin(AnySymbol())

    def when_blank(self) -> Table:
        """Open a row matching a blank square."""
        return self._begin(BlankSquare())

    def always(self) -> Table:
        """Open a row matching any square unconditionally (Turing's empty symbol column)."""
        return self._begin(Always())

    # ----------------------------------------------------------------- operation verbs
    def _op(self, op: Operation) -> Table:
        if self._matcher is None:
            raise ValueError(f'operation before .when*() in {self.name!r}')
        self._ops.append(op)
        return self

    def write(self, symbol: str) -> Table:
        """Append a Print operation."""
        return self._op(Print(symbol))

    def print(self, symbol: str) -> Table:
        """Alias of :meth:`write` (mirrors Turing's "P")."""
        return self._op(Print(symbol))

    def erase(self) -> Table:
        """Append an Erase operation."""
        return self._op(Erase())

    def left(self, n: int = 1) -> Table:
        """Append ``n`` move-left operations."""
        for _ in range(n):
            self._op(MoveLeft())
        return self

    def right(self, n: int = 1) -> Table:
        """Append ``n`` move-right operations."""
        for _ in range(n):
            self._op(MoveRight())
        return self

    def stay(self) -> Table:
        """Append a no-move operation."""
        return self._op(Stay())

    # ------------------------------------------------------------------- row closer
    def goto(self, term: str) -> Table:
        """Close the current row, sending the machine to ``term``."""
        if self._matcher is None:
            raise ValueError(f'.goto() without .when*() in {self.name!r}')
        self.rows.append(Row(self._matcher, tuple(self._ops), parse_term(term)))
        self._matcher = None
        self._ops = []
        return self


@dataclass(frozen=True, slots=True)
class Alias:
    """An abbreviation: a state that rewrites to ``body`` with no tape action."""

    name: str
    params: tuple[str, ...]
    body: Term

    @property
    def arity(self) -> int:
        return len(self.params)

    @property
    def key(self) -> tuple[str, int]:
        return (self.name, self.arity)


type Entry = Table | Alias


class ProgramPort(Protocol):
    """The lookup the engine needs from a program of m-functions (driven port)."""

    def lookup(self, name: str, arity: int) -> Entry: ...


def m_function(name: str, *params: str) -> Table:
    """Start building a tabular m-function ``name`` with the given formal parameters."""
    return Table(name, params)


def alias(name: str, *params: str, body: str) -> Alias:
    """Define ``name`` as an abbreviation for the term ``body`` (Turing's definitional form)."""
    return Alias(name, params, parse_term(body))


class Program:
    """A registry of tables and aliases keyed by ``(name, arity)``."""

    def __init__(self, *entries: Entry) -> None:
        self._entries: dict[tuple[str, int], Entry] = {}
        self.extend(*entries)

    def add(self, entry: Entry) -> Program:
        """Register a single table or alias."""
        self._entries[entry.key] = entry
        return self

    def extend(self, *entries: Entry) -> Program:
        """Register several tables / aliases."""
        for entry in entries:
            self.add(entry)
        return self

    def entries(self) -> list[Entry]:
        """Return all registered tables and aliases."""
        return list(self._entries.values())

    def lookup(self, name: str, arity: int) -> Entry:
        """Return the entry for ``(name, arity)``."""
        try:
            return self._entries[(name, arity)]
        except KeyError:
            raise KeyError(f'no m-function {name}/{arity}') from None

    def __contains__(self, key: tuple[str, int]) -> bool:
        return key in self._entries

    def __or__(self, other: Program) -> Program:
        merged = Program()
        merged._entries = {**self._entries, **other._entries}
        return merged
