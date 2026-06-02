"""Unit tests for the standard m-function library, via small driver machines.

Each test lays symbols out on Turing's alternate squares (figures on even squares, markers
on the interleaving odd squares) and drives a library m-function to a sentinel ``halt``
m-configuration, then inspects the tape.
"""

import pytest

from turing_machine import SCHWA, Machine, Tape
from turing_machine.stdlib import library


S = SCHWA
LIB = library()


def drive(start: str, tape: Tape, limit: int = 100_000) -> Machine:
    machine = Machine(LIB, start=start, tape=tape)
    steps = 0
    while machine.config.name != 'halt':
        machine.step()
        steps += 1
        assert steps < limit, f'did not halt; stuck near {machine.state}'
    return machine


def test_f_finds_leftmost_alpha() -> None:
    tape = Tape.of(S, 'a', 'x', 'b').head_at(3)
    assert drive('f(halt, missing, x)', tape).tape.head == 2


def test_f_reports_absence() -> None:
    # no x on the tape -> f routes to its B (not-found) target, here 'halt'
    tape = Tape.of(S, 'a', 'b').head_at(2)
    assert drive('f(found, halt, x)', tape).config.name == 'halt'


def test_e_erases_first_marker() -> None:
    cells = drive('e(halt, missing, x)', Tape.of(S, 'a', 'x', 'b').head_at(3)).tape.cells()
    assert 'x' not in cells.values()


def test_pe_prints_at_the_end() -> None:
    # figures on even squares: ə . 0 . 0  -> append y at the next free even square (6)
    tape = Tape.of(S, None, '0', None, '0').head_at(0)
    cells = drive('pe(halt, y)', tape).tape.cells()
    assert cells[6] == 'y'


def test_c_copies_marked_symbol_to_end() -> None:
    # figure 1 at square 2, marked by x at square 3
    tape = Tape.of(S, None, '1', 'x').head_at(0)
    cells = drive('c(halt, missing, x)', tape).tape.cells()
    assert cells[4] == '1' and cells[2] == '1'


def test_ce_copies_and_erases_every_marker() -> None:
    # figures 1@2 (a@3) and 0@4 (a@5)
    tape = Tape.of(S, None, '1', 'a', '0', 'a').head_at(0)
    cells = drive('ce(halt, a)', tape).tape.cells()
    assert cells[6] == '1' and cells[8] == '0'
    assert 'a' not in cells.values()


@pytest.mark.parametrize(('left', 'right', 'expected_halt'), [('1', '1', 'C'), ('1', '0', 'A')])
def test_cp_compares_marked_symbols(left: str, right: str, expected_halt: str) -> None:
    # figure(left)@2 marked a@3 ; figure(right)@4 marked b@5
    tape = Tape.of(S, None, left, 'a', right, 'b').head_at(0)
    start = 'cp(halt, mismatch, a, b)' if expected_halt == 'C' else 'cp(equal, halt, a, b)'
    assert drive(start, tape).config.name == 'halt'


def test_cpe_compares_and_erases_on_match() -> None:
    tape = Tape.of(S, None, '1', 'a', '1', 'b').head_at(0)
    machine = drive('cpe(halt, mismatch, a, b)', tape)
    cells = machine.tape.cells()
    assert 'a' not in cells.values() and 'b' not in cells.values()
    assert cells[2] == '1' and cells[4] == '1'
