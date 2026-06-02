"""Greek and Fraktur glyph support in the DSL, plus the ASCII spellings.

Covers token classification across the whole of each script and end-to-end runs proving a
machine computes the same sequence however its variables are spelled.
"""

import pytest
from examples.glyph_alternating import START as GLYPH_START, M as GLYPH_M

from turing_machine import SCHWA, Machine, Program, Tape, alias, m_function
from turing_machine.symbols import GREEK_NAMES, is_m_config_var, is_symbol_var
from turing_machine.terms import MApp, MVar, SVar, parse_term


# The 26 Fraktur capitals A–Z; C, H, I, R, Z live in the Letterlike block (ℭ ℌ ℑ ℜ ℨ).
FRAKTUR_CAPITALS = '𝔄𝔅ℭ𝔇𝔈𝔉𝔊ℌℑ𝔍𝔎𝔏𝔐𝔑𝔒𝔓𝔔ℜ𝔖𝔗𝔘𝔙𝔚𝔛𝔜ℨ'
FRAKTUR_LOWER = '𝔞𝔟𝔠𝔡𝔢𝔣𝔤𝔥𝔦𝔧𝔨𝔩𝔪𝔫𝔬𝔭𝔮𝔯𝔰𝔱𝔲𝔳𝔴𝔵𝔶𝔷'
GREEK_LOWER = 'αβγδεζηθικλμνξοπρστυφχψω'


# --------------------------------------------------------------------- classification


@pytest.mark.parametrize('glyph', list(GREEK_LOWER))
def test_every_greek_glyph_is_a_symbol_var(glyph: str) -> None:
    assert is_symbol_var(glyph)
    assert not is_m_config_var(glyph)


@pytest.mark.parametrize('name', sorted(GREEK_NAMES))
def test_every_spelled_greek_name_is_a_symbol_var(name: str) -> None:
    assert is_symbol_var(name)
    assert not is_m_config_var(name)


@pytest.mark.parametrize('cap', list(FRAKTUR_CAPITALS))
def test_every_fraktur_capital_is_an_m_config_var(cap: str) -> None:
    assert is_m_config_var(cap)
    assert not is_symbol_var(cap)


@pytest.mark.parametrize('low', list(FRAKTUR_LOWER))
def test_fraktur_lowercase_are_names_not_variables(low: str) -> None:
    # lower-case Fraktur are concrete m-config names: neither kind of variable
    assert not is_m_config_var(low)
    assert not is_symbol_var(low)


@pytest.mark.parametrize('cap', ['A', 'B', 'C', 'Z'])
def test_ascii_capitals_are_m_config_vars(cap: str) -> None:
    assert is_m_config_var(cap)


def test_schwa_is_not_a_variable() -> None:
    assert not is_symbol_var(SCHWA)
    assert not is_m_config_var(SCHWA)


# ----------------------------------------------------------------------------- parsing


def test_parser_classifies_spelled_tokens() -> None:
    assert parse_term('f(C, B, alpha)') == MApp('f', (MVar('C'), MVar('B'), SVar('alpha')))


def test_parser_classifies_glyph_tokens() -> None:
    assert parse_term('f(ℭ, 𝔅, α)') == MApp('f', (MVar('ℭ'), MVar('𝔅'), SVar('α')))


# -------------------------------------------------------------------------- end to end


def _alternating(cap: str, sym: str) -> Program:
    """The 0101… machine, parameterised by which tokens spell its two variables."""
    return Program(
        m_function('emit', cap, sym).always().write(sym).right().goto(cap),
        m_function('skip', cap).always().right().goto(cap),
        alias('a', body='emit(b, 0)'),
        alias('b', body='skip(c)'),
        alias('c', body='emit(d, 1)'),
        alias('d', body='skip(a)'),
    )


# Two independent axes, illustrated with the letter B (`B -> beta -> β -> 𝔅`):
#   * the m-configuration variable "B" may be written ASCII `B` or Fraktur `𝔅`;
#   * the symbol variable "beta" may be written spelled `beta` or as the glyph `β`.
# `B`/`𝔅` are capitals (one kind), `beta`/`β` are Greek (the other) — they are NOT
# interchangeable across kinds, but each spelling within a kind must behave identically.
M_CONFIG_VAR_SPELLINGS = ['B', '𝔅']
SYMBOL_VAR_SPELLINGS = ['beta', 'β']


@pytest.mark.parametrize('sym', SYMBOL_VAR_SPELLINGS)
@pytest.mark.parametrize('cap', M_CONFIG_VAR_SPELLINGS)
def test_any_variable_spelling_computes_the_same_sequence(cap: str, sym: str) -> None:
    assert Machine(_alternating(cap, sym), start='a', tape=Tape.blank()).run(figures=10) == '0101010101'


def test_example_glyph_machine_runs() -> None:
    assert Machine(GLYPH_M, start=GLYPH_START, tape=Tape.blank()).run(figures=10) == '0101010101'


def test_lowercase_fraktur_state_names_run() -> None:
    program = Program(
        m_function('𝔞').when_blank().write('0').right().goto('𝔟'),
        m_function('𝔟').when_blank().write('1').right().goto('𝔞'),
    )
    assert Machine(program, start='𝔞', tape=Tape.blank()).run(figures=6) == '010101'


def test_glyph_parameterised_find_locates_leftmost_symbol() -> None:
    # a self-contained copy of the library's `f`, written entirely in glyphs
    program = Program(
        m_function('find', 'ℭ', '𝔅', 'α')
        .when(SCHWA)
        .left()
        .goto('find1(ℭ, 𝔅, α)')
        .when_not(SCHWA)
        .left()
        .goto('find(ℭ, 𝔅, α)')
        .when_blank()
        .left()
        .goto('find(ℭ, 𝔅, α)'),
        m_function('find1', 'ℭ', '𝔅', 'α')
        .when('α')
        .goto('ℭ')
        .when_not('α')
        .right()
        .goto('find1(ℭ, 𝔅, α)')
        .when_blank()
        .right()
        .goto('find2(ℭ, 𝔅, α)'),
        m_function('find2', 'ℭ', '𝔅', 'α')
        .when('α')
        .goto('ℭ')
        .when_not('α')
        .right()
        .goto('find1(ℭ, 𝔅, α)')
        .when_blank()
        .right()
        .goto('𝔅'),
    )
    tape = Tape.of(SCHWA, 'a', 'x', 'b').head_at(3)
    machine = Machine(program, start='find(halt, missing, x)', tape=tape)
    while machine.config.name != 'halt':
        machine.step()
    assert machine.tape.head == 2
