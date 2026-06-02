"""The ``turing`` command line: ``uv run python -m turing --help``.

Sub-commands wrap the :mod:`turing_machine` library:

* ``run``     -- run a machine module and print its computed figure sequence;
* ``encode``  -- print the §5 Standard Description / Description Number;
* ``expand``  -- print the ground complete table (m-functions expanded away);
* ``library`` -- list the standard m-functions that ship built in.

This adapter depends on the :class:`~turing_machine.Interpreter` *input port*; the concrete
:class:`~turing_machine.Machine` is wired in only as the default factory (``build``), so an
alternative interpreter can be injected. A *machine module* is any importable module (e.g.
``examples.machine_ii``) exposing ``M`` (a program) and ``START``, and optionally ``TAPE``.
"""

import argparse
import importlib
import sys
from collections.abc import Callable, Sequence

from turing_machine import Interpreter, Machine, Program, ProgramPort, Step, Tape, TapePort
from turing_machine.encode import dn, sd
from turing_machine.expand import complete_table
from turing_machine.stdlib import library
from turing_machine.table import Alias


type InterpreterFactory = Callable[[ProgramPort, str, TapePort], Interpreter]


def _use_utf8() -> None:
    reconfigure = getattr(sys.stdout, 'reconfigure', None)
    if callable(reconfigure):
        reconfigure(encoding='utf-8')


def _load(module_name: str) -> tuple[Program, str, TapePort | None]:
    module = importlib.import_module(module_name)
    program: Program = module.M
    start: str = module.START
    tape: TapePort | None = getattr(module, 'TAPE', None)
    return program, start, tape


def _format_step(step: Step, machine: Interpreter) -> str:
    read = '_' if step.scanned is None else step.scanned
    printed = ''.join(step.printed)
    printed = f'  print {printed}' if printed else ''
    return f'{step.n:5}  {step.state:<34}  read {read}{printed}\n        {machine.tape.window()}'


def _cmd_run(args: argparse.Namespace, build: InterpreterFactory) -> int:
    program, start, tape = _load(args.module)
    machine: Interpreter = build(program, args.start or start, tape if tape is not None else Tape.blank())

    def trace(step: Step) -> None:
        print(_format_step(step, machine))

    on_step = trace if args.trace else None
    print(machine.run(figures=args.figures, max_steps=args.max_steps, on_step=on_step))
    return 0


def _cmd_encode(args: argparse.Namespace, build: InterpreterFactory) -> int:
    program, start, _ = _load(args.module)
    start = args.start or start
    if args.sd or not args.dn:
        print(sd(program, start))
    if args.dn or not args.sd:
        print(dn(program, start))
    return 0


def _cmd_expand(args: argparse.Namespace, build: InterpreterFactory) -> int:
    program, start, _ = _load(args.module)
    table = complete_table(program, args.start or start)
    print(f'{len(table.order)} m-configurations, {len(table.instructions)} instructions')
    for instr in table.instructions:
        read = '_' if instr.read is None else instr.read
        write = '_' if instr.write is None else instr.write
        print(f'  {instr.config:<28} {read} -> {write} {instr.move}  {instr.nxt}')
    return 0


def _cmd_library(args: argparse.Namespace, build: InterpreterFactory) -> int:
    for entry in sorted(library().entries(), key=lambda e: e.key):
        kind = 'alias' if isinstance(entry, Alias) else 'table'
        print(f'  {entry.name}/{entry.arity:<2} {kind}')
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the ``turing`` argument parser with its sub-commands."""
    parser = argparse.ArgumentParser(
        prog='turing', description='Run and inspect Turing machines written in m-function notation.'
    )
    subcommands = parser.add_subparsers(dest='command', required=True, metavar='<command>')

    run = subcommands.add_parser('run', help='run a machine and print its computed sequence')
    run.add_argument('module', help='module exposing M (a program) and START (str)')
    run.add_argument('--figures', type=int, default=None, help='stop after N figures')
    run.add_argument('--max-steps', type=int, default=1_000_000, help='hard step cap')
    run.add_argument('--start', default=None, help='override the start m-configuration')
    run.add_argument('--trace', action='store_true', help='print every step')
    run.set_defaults(func=_cmd_run)

    encode = subcommands.add_parser('encode', help='print the Standard Description / Description Number')
    encode.add_argument('module', help='module exposing M and START')
    encode.add_argument('--start', default=None, help='override the start m-configuration')
    encode.add_argument('--sd', action='store_true', help='print only the Standard Description')
    encode.add_argument('--dn', action='store_true', help='print only the Description Number')
    encode.set_defaults(func=_cmd_encode)

    expand = subcommands.add_parser('expand', help='print the ground complete table')
    expand.add_argument('module', help='module exposing M and START')
    expand.add_argument('--start', default=None, help='override the start m-configuration')
    expand.set_defaults(func=_cmd_expand)

    lib = subcommands.add_parser('library', help='list the standard m-functions')
    lib.set_defaults(func=_cmd_library)

    return parser


def main(argv: Sequence[str] | None = None, *, build: InterpreterFactory = Machine) -> int:
    """Entry point for ``python -m turing`` and the ``turing`` console script.

    ``build`` is the interpreter factory (the :class:`~turing_machine.Interpreter`
    implementation); it defaults to :class:`~turing_machine.Machine` and can be injected.
    """
    _use_utf8()
    args = build_parser().parse_args(argv)
    return args.func(args, build)
