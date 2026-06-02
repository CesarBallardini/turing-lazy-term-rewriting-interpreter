"""Driven (output) ports for the tape.

`TapeOps` is the narrow write side an :class:`~turing_machine.table.Operation` needs;
`TapePort` adds the read side the engine and tracing use. Concrete tapes (the adapters)
conform structurally -- see :class:`turing_machine.tape.Tape`. This module depends only on
:mod:`turing_machine.symbols`, so both the engine and the tape adapter may reference it
without inverting the dependency rule.
"""

from typing import Protocol

from .symbols import Symbol


class TapeOps(Protocol):
    """The tape mutations a row's operation may invoke (write side)."""

    def write(self, symbol: Symbol) -> object: ...
    def erase(self) -> object: ...
    def move_left(self) -> object: ...
    def move_right(self) -> object: ...


class TapePort(TapeOps, Protocol):
    """The full tape interface consumers see: the write side plus reading/inspection."""

    def read(self) -> Symbol | None: ...

    @property
    def head(self) -> int: ...

    def cells(self) -> dict[int, Symbol]: ...

    def window(self, radius: int = 12, blank: str = '_') -> str: ...
