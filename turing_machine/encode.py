"""§5: the Standard Description (S.D.) and Description Number (D.N.) of a machine.

A machine is first expanded to a ground :class:`~turing_machine.expand.CompleteTable`. Its
m-configurations are numbered ``q1`` (the start) onward and its symbols ``S0`` (blank),
``S1`` = ``0``, ``S2`` = ``1``, then the rest in order of appearance. Each instruction
``qi Sj Sk <move> qm`` becomes ``D A{i}  D C{j}  D C{k}  <L|R|N>  D A{m} ;`` (the S.D.), and
mapping ``A→1 C→2 D→3 L→4 R→5 N→6 ;→7`` yields the integer D.N.
"""

from .expand import CompleteTable, complete_table
from .symbols import Symbol
from .table import Program


_DIGITS = {'A': '1', 'C': '2', 'D': '3', 'L': '4', 'R': '5', 'N': '6', ';': '7'}


class _Numbering:
    def __init__(self, table: CompleteTable) -> None:
        self.config_no = {name: i + 1 for i, name in enumerate(table.order)}
        self.symbol_no: dict[Symbol | None, int] = {None: 0}
        for i, symbol in enumerate(table.symbols, start=1):
            self.symbol_no[symbol] = i


def _m_config(i: int) -> str:
    return 'D' + 'A' * i


def _symbol(j: int) -> str:
    return 'D' + 'C' * j


def standard_description(program: Program, start: str) -> str:
    """Return the Standard Description (S.D.) string of the machine."""
    table = complete_table(program, start)
    nums = _Numbering(table)
    pieces: list[str] = []
    for instr in table.instructions:
        i = nums.config_no[instr.config]
        j = nums.symbol_no[instr.read]
        k = nums.symbol_no[instr.write]
        m = nums.config_no[instr.nxt]
        pieces.append(f'{_m_config(i)}{_symbol(j)}{_symbol(k)}{instr.move}{_m_config(m)};')
    return ''.join(pieces)


def sd(program: Program, start: str) -> str:
    """Alias of :func:`standard_description`."""
    return standard_description(program, start)


def description_number(program: Program, start: str) -> int:
    """Return the Description Number (D.N.) integer of the machine."""
    return int(''.join(_DIGITS[ch] for ch in standard_description(program, start)))


def dn(program: Program, start: str) -> int:
    """Alias of :func:`description_number`."""
    return description_number(program, start)
