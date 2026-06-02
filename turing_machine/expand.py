"""Macro-expansion to Turing's ground "complete table" (§4/§5 substitution).

Two transformations live here:

* :func:`normalize` rewrites every row so its operation sequence is a *single* standard
  instruction -- at most one print/erase followed by at most one move -- splitting longer
  sequences across freshly minted auxiliary m-configurations (Turing's note that letters
  ``L``/``R`` appearing repeatedly can be removed by adding m-configurations).
* :func:`complete_table` walks the reachable ground configurations and, for each scanned
  symbol a row matches, emits one concrete instruction -- the table with no m-functions and
  no abbreviations left.
"""

from collections import deque
from dataclasses import dataclass

from .machine import resolve_and_select
from .symbols import SCHWA, Symbol
from .table import (
    Alias,
    Always,
    Erase,
    Literal,
    MoveLeft,
    MoveRight,
    Operation,
    Print,
    Program,
    Row,
    Stay,
    Table,
    m_function,
)
from .terms import MApp, as_config, format_term, parse_term, substitute


type Move = str  # 'L', 'R' or 'N'


# --------------------------------------------------------------------------- normalize


def _group_ops(ops: tuple[Operation, ...]) -> list[tuple[Operation, ...]]:
    """Split an operation sequence into standard instructions (≤1 print/erase, ≤1 move)."""
    groups: list[tuple[Operation, ...]] = []
    index = 0
    count = len(ops)
    while index < count:
        group: list[Operation] = []
        if isinstance(ops[index], Print | Erase):
            group.append(ops[index])
            index += 1
        if index < count and isinstance(ops[index], MoveLeft | MoveRight):
            group.append(ops[index])
            index += 1
        if not group:
            group.append(ops[index])  # a lone move or a Stay
            index += 1
        groups.append(tuple(group))
    return groups or [()]


def normalize(program: Program) -> Program:
    """Return an equivalent program in which every row is a single standard instruction."""
    out = Program()
    for entry in program.entries():
        if isinstance(entry, Alias):
            out.add(entry)
            continue
        table = Table(entry.name, entry.params)
        for row_index, row in enumerate(entry.rows):
            groups = _group_ops(row.ops)
            if len(groups) <= 1:
                table.rows.append(Row(row.matcher, groups[0] if groups else (), row.goto))
                continue
            head, *tail = groups
            aux_names = [f'{entry.name}~{row_index}~{i}' for i in range(1, len(groups))]
            targets = [parse_term(name) for name in aux_names]
            table.rows.append(Row(row.matcher, head, targets[0]))
            for i, ops in enumerate(tail):
                goto = targets[i + 1] if i + 1 < len(targets) else row.goto
                aux = Table(aux_names[i], ())
                aux.rows.append(Row(Always(), ops, goto))
                out.add(aux)
        out.add(table)
    return out


# ----------------------------------------------------------------------- complete table


@dataclass(frozen=True, slots=True)
class Instruction:
    """One ground instruction: in m-config ``config`` reading ``read`` ..."""

    config: str
    read: Symbol | None
    write: Symbol | None
    move: Move
    nxt: str


@dataclass(frozen=True, slots=True)
class CompleteTable:
    """A fully ground machine: ordered m-configs, symbol alphabet, and instructions."""

    start: str
    order: tuple[str, ...]
    symbols: tuple[Symbol, ...]
    instructions: tuple[Instruction, ...]


def _literal_alphabet(program: Program) -> list[Symbol]:
    found: list[Symbol] = []

    def note(symbol: Symbol) -> None:
        if symbol not in found:
            found.append(symbol)

    for symbol in ('0', '1', SCHWA):
        note(symbol)
    for entry in program.entries():
        if isinstance(entry, Alias):
            continue
        for row in entry.rows:
            matcher = row.matcher
            if isinstance(matcher, Literal):
                note(matcher.token)
            for op in row.ops:
                if isinstance(op, Print):
                    note(op.token)
    return found


def _effect(row: Row, scanned: Symbol | None, env_symbols: dict[str, Symbol]) -> tuple[Symbol | None, Move]:
    write: Symbol | None = scanned
    move: Move = 'N'
    for op in row.ops:
        match op:
            case Erase():
                write = None
            case Print(token):
                write = env_symbols.get(token, token)
            case MoveLeft():
                move = 'L'
            case MoveRight():
                move = 'R'
            case Stay():
                move = 'N'
            case _:
                pass
    return write, move


def complete_table(program: Program, start: str) -> CompleteTable:
    """Expand ``program`` from ``start`` into a ground :class:`CompleteTable`."""
    flat = normalize(program)
    alphabet = _literal_alphabet(flat)
    scan: list[Symbol | None] = [None, *alphabet]

    start_config = as_config(parse_term(start))
    start_key = format_term(start_config)
    order: list[str] = [start_key]
    known: dict[str, MApp] = {start_key: start_config}
    queue: deque[str] = deque([start_key])
    instructions: list[Instruction] = []

    while queue:
        key = queue.popleft()
        config = known[key]
        for symbol in scan:
            selection = resolve_and_select(flat, config, symbol)
            if selection is None:
                continue
            write, move = _effect(selection.row, symbol, selection.env.symbols)
            nxt = as_config(substitute(selection.row.goto, selection.env))
            nxt_key = format_term(nxt)
            if nxt_key not in known:
                known[nxt_key] = nxt
                order.append(nxt_key)
                queue.append(nxt_key)
            instructions.append(Instruction(key, symbol, write, move, nxt_key))

    return CompleteTable(
        start=start_key, order=tuple(order), symbols=tuple(alphabet), instructions=tuple(instructions)
    )


def to_program(table: CompleteTable) -> tuple[Program, str]:
    """Turn a ground :class:`CompleteTable` back into a runnable flat program.

    Every distinct configuration becomes a 0-ary m-configuration renamed ``q1`` (the start)
    onward, so the result runs without any m-functions. Returns the program and its start.
    """
    names = {config: f'q{i + 1}' for i, config in enumerate(table.order)}
    by_config: dict[str, list[Instruction]] = {config: [] for config in table.order}
    for instr in table.instructions:
        by_config[instr.config].append(instr)

    program = Program()
    for config in table.order:
        builder = m_function(names[config])
        for instr in by_config[config]:
            builder.when_blank() if instr.read is None else builder.when(instr.read)
            if instr.write != instr.read:
                builder.erase() if instr.write is None else builder.write(instr.write)
            if instr.move == 'L':
                builder.left()
            elif instr.move == 'R':
                builder.right()
            builder.goto(names[instr.nxt])
        program.add(builder)
    return program, names[table.start]
