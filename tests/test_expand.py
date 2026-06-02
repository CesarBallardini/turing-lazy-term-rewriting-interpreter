"""Tests for macro-expansion: normalisation and the ground complete table."""

from examples.machine_i import START as START_I, M as MACHINE_I
from examples.machine_ii import START as START_II, M as MACHINE_II

from turing_machine import Machine, Tape
from turing_machine.expand import complete_table, normalize, to_program


def test_normalize_preserves_machine_ii() -> None:
    flat = normalize(MACHINE_II)
    assert Machine(flat, start=START_II, tape=Tape.blank()).run(figures=15) == '001011011101111'


def test_complete_table_machine_i_is_standard_form() -> None:
    table = complete_table(MACHINE_I, START_I)
    assert table.order == ('q1', 'q2', 'q3', 'q4')
    assert len(table.instructions) == 4  # one line per m-config, all reading blank


def test_expanded_machine_ii_matches_lazy() -> None:
    table = complete_table(MACHINE_II, START_II)
    program, start = to_program(table)
    lazy = Machine(MACHINE_II, start=START_II, tape=Tape.blank()).run(figures=15)
    ground = Machine(program, start=start, tape=Tape.blank()).run(figures=15)
    assert ground == lazy == '001011011101111'
