"""A two-way-infinite tape with both an engine interface and a fluent construction API.

Blank squares are simply absent from the backing store; :meth:`read` returns ``None`` for
them. Every mutator returns ``self`` so initial tapes read fluently::

    Tape().write('ə').right().write('0').right(2).write('1').home()
    Tape.of('ə', '0', '1')
"""

from .ports import TapePort
from .symbols import Symbol


class Tape(TapePort):
    """A dict-backed two-way-infinite tape with a movable head (the `TapePort` adapter)."""

    def __init__(self) -> None:
        self._cells: dict[int, Symbol] = {}
        self._head: int = 0

    # ----------------------------------------------------------------- constructors
    @classmethod
    def blank(cls) -> Tape:
        """Return an all-blank tape with the head at position 0."""
        return cls()

    @classmethod
    def of(cls, *symbols: Symbol | None) -> Tape:
        """Return a tape with ``symbols`` written left-to-right from 0; head left at 0."""
        tape = cls()
        for index, symbol in enumerate(symbols):
            if symbol is not None:
                tape._cells[index] = symbol
        return tape

    # ------------------------------------------------------------------ engine interface
    def read(self) -> Symbol | None:
        """Return the scanned symbol, or ``None`` if the square is blank."""
        return self._cells.get(self._head)

    def write(self, symbol: Symbol) -> Tape:
        """Print ``symbol`` on the scanned square."""
        self._cells[self._head] = symbol
        return self

    def erase(self) -> Tape:
        """Blank the scanned square."""
        self._cells.pop(self._head, None)
        return self

    def move_left(self) -> Tape:
        """Shift the head one square to the left."""
        self._head -= 1
        return self

    def move_right(self) -> Tape:
        """Shift the head one square to the right."""
        self._head += 1
        return self

    # --------------------------------------------------------------- fluent construction
    def left(self, n: int = 1) -> Tape:
        """Move the head ``n`` squares left."""
        self._head -= n
        return self

    def right(self, n: int = 1) -> Tape:
        """Move the head ``n`` squares right."""
        self._head += n
        return self

    def home(self) -> Tape:
        """Return the head to position 0."""
        self._head = 0
        return self

    def head_at(self, position: int) -> Tape:
        """Place the head at ``position``."""
        self._head = position
        return self

    # ---------------------------------------------------------------------- inspection
    @property
    def head(self) -> int:
        """The current head position."""
        return self._head

    def cells(self) -> dict[int, Symbol]:
        """A copy of the non-blank cells."""
        return dict(self._cells)

    def bounds(self) -> tuple[int, int]:
        """The (min, max) written index, or (head, head) when the tape is blank."""
        if not self._cells:
            return (self._head, self._head)
        return (min(self._cells), max(self._cells))

    def window(self, radius: int = 12, blank: str = '_') -> str:
        """Render the cells within ``radius`` of the head, marking the scanned square."""
        written_lo, written_hi = self.bounds()
        lo = min(self._head - radius, written_lo)
        hi = max(self._head + radius, written_hi)
        parts: list[str] = []
        for index in range(lo, hi + 1):
            symbol = self._cells.get(index, blank)
            parts.append(f'[{symbol}]' if index == self._head else f' {symbol} ')
        return ''.join(parts).strip()
