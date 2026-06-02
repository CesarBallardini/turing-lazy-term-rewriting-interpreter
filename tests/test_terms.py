"""Unit tests for term parsing, classification and substitution."""

from turing_machine.symbols import SCHWA
from turing_machine.terms import (
    Atom,
    Bindings,
    MApp,
    MVar,
    SVar,
    Sym,
    as_config,
    bind_params,
    format_term,
    parse_term,
    substitute,
)


def test_parse_classifies_leaves_by_convention() -> None:
    term = parse_term('f(C, B, alpha)')
    assert term == MApp('f', (MVar('C'), MVar('B'), SVar('alpha')))


def test_parse_bare_lowercase_is_atom() -> None:
    assert parse_term('q1') == Atom('q1')
    assert parse_term('x') == Atom('x')


def test_format_round_trips() -> None:
    text = 'cpe(e(C, C, beta), A, alpha, beta)'
    assert format_term(parse_term(text)) == text


def test_bind_params_uses_parameter_kind() -> None:
    # symbol parameter consumes a symbol; m-config parameter consumes a sub-config
    config = as_config(parse_term('f(halt, missing, x)'))
    env = bind_params(('C', 'B', 'alpha'), config.args)
    assert env.symbols['alpha'] == 'x'
    assert env.m_configs['C'] == MApp('halt', ())


def test_substitute_grounds_a_goto_term() -> None:
    env = Bindings(symbols={'beta': '1'}, m_configs={'C': MApp('halt', ())})
    result = substitute(parse_term('pe(C, beta)'), env)
    assert result == MApp('pe', (MApp('halt', ()), Sym('1')))


def test_schwa_is_a_literal_symbol() -> None:
    assert parse_term(SCHWA) == Atom(SCHWA)
