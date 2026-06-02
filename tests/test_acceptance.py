"""BDD acceptance tests (pytest-bdd) for the engine, library, encoding and expansion.

All scenarios in ``tests/features`` are bound here; the step definitions below cover them.
"""
# pyright: reportUnusedFunction=false
# (pytest-bdd registers the step functions below via decorators.)

import importlib
import shlex
from types import ModuleType, SimpleNamespace
from typing import TypedDict

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from turing import cli

from turing_machine import Machine, Program, Stuck, Tape, alias, m_function
from turing_machine.encode import dn, sd
from turing_machine.expand import complete_table, to_program
from turing_machine.stdlib import library


scenarios('features')

LIB = library()


class Outcome(TypedDict):
    machine: Machine
    stuck: bool


class Expansion(TypedDict):
    module: ModuleType
    program: Program
    start: str


# ---------------------------------------------------------------- example-machine steps


@given(parsers.parse('the example machine "{name}"'), target_fixture='machine_mod')
def _machine_mod(name: str) -> ModuleType:
    return importlib.import_module(f'examples.{name}')


@when(parsers.parse('it runs for {n:d} figures'), target_fixture='sequence')
def _sequence(machine_mod: ModuleType, n: int) -> str:
    return Machine(machine_mod.M, start=machine_mod.START, tape=Tape.blank()).run(figures=n)


@then(parsers.parse('the computed sequence is "{expected}"'))
def _check_sequence(sequence: str, expected: str) -> None:
    assert sequence == expected


# ----------------------------------------------------------------------- encoding steps


@then(parsers.parse('its standard description is "{expected}"'))
def _check_sd(machine_mod: ModuleType, expected: str) -> None:
    assert sd(machine_mod.M, machine_mod.START) == expected


@then(parsers.parse('its description number is "{expected}"'))
def _check_dn(machine_mod: ModuleType, expected: str) -> None:
    assert str(dn(machine_mod.M, machine_mod.START)) == expected


# Turing's §5 letter→digit map; stated independently here to check encode against it.
_LETTER_TO_DIGIT = {'A': '1', 'C': '2', 'D': '3', 'L': '4', 'R': '5', 'N': '6', ';': '7'}
_DIGIT_TO_LETTER = {digit: letter for letter, digit in _LETTER_TO_DIGIT.items()}


@then('mapping its standard description to digits yields its description number')
def _sd_maps_to_dn(machine_mod: ModuleType) -> None:
    description = sd(machine_mod.M, machine_mod.START)
    mapped = int(''.join(_LETTER_TO_DIGIT[ch] for ch in description))
    assert mapped == dn(machine_mod.M, machine_mod.START)


@then('mapping its description number back to letters yields its standard description')
def _dn_maps_back_to_sd(machine_mod: ModuleType) -> None:
    digits = str(dn(machine_mod.M, machine_mod.START))
    recovered = ''.join(_DIGIT_TO_LETTER[digit] for digit in digits)
    assert recovered == sd(machine_mod.M, machine_mod.START)


# ---------------------------------------------------------------------- expansion steps


@when('it is expanded to a ground complete table', target_fixture='expansion')
def _expand(machine_mod: ModuleType) -> Expansion:
    program, start = to_program(complete_table(machine_mod.M, machine_mod.START))
    return {'module': machine_mod, 'program': program, 'start': start}


@then(parsers.parse('the expansion computes the same first {n:d} figures'))
def _same_figures(expansion: Expansion, n: int) -> None:
    module = expansion['module']
    lazy = Machine(module.M, start=module.START, tape=Tape.blank()).run(figures=n)
    ground = Machine(expansion['program'], start=expansion['start'], tape=Tape.blank()).run(figures=n)
    assert ground == lazy
    assert len(lazy) == n


# ------------------------------------------------------------- library / tape-DSL steps


@given(parsers.parse('the tape "{layout}" with the head on square {pos:d}'), target_fixture='tape')
def _tape(layout: str, pos: int) -> Tape:
    cells = [None if cell == '.' else cell for cell in layout.split()]
    return Tape.of(*cells).head_at(pos)


@when(parsers.parse('I run the library m-function "{term}"'), target_fixture='outcome')
def _run_library(tape: Tape, term: str) -> Outcome:
    machine = Machine(LIB, start=term, tape=tape)
    steps = 0
    try:
        while machine.config.name != 'halt':
            machine.step()
            steps += 1
            assert steps < 200_000, f'did not halt near {machine.state}'
    except Stuck:
        return {'machine': machine, 'stuck': True}
    return {'machine': machine, 'stuck': False}


@then(parsers.parse('the head rests on square {pos:d}'))
def _head_rests(outcome: Outcome, pos: int) -> None:
    assert outcome['machine'].tape.head == pos


@then(parsers.parse('the machine reaches m-configuration "{name}"'))
def _reaches(outcome: Outcome, name: str) -> None:
    assert outcome['machine'].config.name == name


@then(parsers.parse('square {pos:d} holds "{symbol}"'))
def _square_holds(outcome: Outcome, pos: int, symbol: str) -> None:
    assert outcome['machine'].tape.cells().get(pos) == symbol


@then(parsers.parse('no square holds "{symbol}"'))
def _no_square_holds(outcome: Outcome, symbol: str) -> None:
    assert symbol not in outcome['machine'].tape.cells().values()


@then('the machine gets stuck')
def _gets_stuck(outcome: Outcome) -> None:
    assert outcome['stuck']


# ----------------------------------------------------------------------- figures steps


@then('the computed sequence uses only the digits 0 and 1')
def _only_digits(sequence: str) -> None:
    assert sequence
    assert set(sequence) <= {'0', '1'}


# --------------------------------------------------------------- notation-equivalence steps


@given(
    parsers.parse('the alternating machine with m-config variable "{cap}" and symbol variable "{sym}"'),
    target_fixture='machine_mod',
)
def _alternating_module(cap: str, sym: str) -> SimpleNamespace:
    program = Program(
        m_function('emit', cap, sym).always().write(sym).right().goto(cap),
        m_function('skip', cap).always().right().goto(cap),
        alias('a', body='emit(b, 0)'),
        alias('b', body='skip(c)'),
        alias('c', body='emit(d, 1)'),
        alias('d', body='skip(a)'),
    )
    return SimpleNamespace(M=program, START='a')


# --------------------------------------------------------------------------- CLI steps


@when(parsers.parse('I run "{command}"'), target_fixture='cli_output')
def _run_cli(command: str, capsys: pytest.CaptureFixture[str]) -> str:
    exit_code = cli.main(shlex.split(command))
    assert exit_code == 0
    return capsys.readouterr().out


@then(parsers.parse('the output is "{expected}"'))
def _output_is(cli_output: str, expected: str) -> None:
    assert cli_output.strip() == expected


@then(parsers.parse('the output contains "{expected}"'))
def _output_contains(cli_output: str, expected: str) -> None:
    assert expected in cli_output


@then(parsers.parse('the last output line is "{expected}"'))
def _last_output_line(cli_output: str, expected: str) -> None:
    assert cli_output.strip().splitlines()[-1] == expected


@then(parsers.parse('the output has more than {n:d} lines'))
def _output_line_count(cli_output: str, n: int) -> None:
    assert len(cli_output.strip().splitlines()) > n


def _tape_windows(cli_output: str) -> list[str]:
    # tape-window lines are the traced lines bearing the head marker
    return [line for line in cli_output.splitlines() if '[' in line]


@then('every traced tape window marks exactly one square with brackets')
def _windows_mark_one_head(cli_output: str) -> None:
    windows = _tape_windows(cli_output)
    assert windows
    for window in windows:
        assert window.count('[') == 1
        assert window.count(']') == 1


@then(parsers.parse('some traced tape window shows the figures "{a}" and "{b}" written on the tape'))
def _window_shows_figures(cli_output: str, a: str, b: str) -> None:
    assert any(a in window and b in window for window in _tape_windows(cli_output))
