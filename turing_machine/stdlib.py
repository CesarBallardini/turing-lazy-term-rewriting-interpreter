"""Turing's standard skeleton tables from §4, as a composable :class:`Program`.

Notation follows the paper directly: Fraktur capitals (``ℭ``, ``𝔅``, ``𝔄``) are
m-configuration variables, Greek small letters (``α``, ``β`` ...) are symbol variables, and
``ə`` (:data:`turing_machine.SCHWA`) is the left-end marker. (ASCII spellings ``C``/``B``/``A`` and
``alpha``/``beta`` also work — see :mod:`turing_machine.symbols` — but the library uses the glyphs.)

Many entries are *aliases* -- pure abbreviations that rewrite to another term -- exactly as
Turing defines them; only a handful (``f``, ``f1``, ``f2``, ``e1``, ``l``, ``r``, ``pe1``,
``c1``, ``re1``, ``q``, ``q1``, ``cp1``, ``cp2``) actually touch the tape.

The library assumes Turing's alternate-square layout: figures live on the F-squares and
markers on the interleaving E-squares, which is why ``pe1`` and ``q`` advance two squares
at a time.

Not included: ``cr`` (copy without erasing the marker). Turing realises it with a marker
re-writing trick whose exact table is not reproduced cleanly here, so rather than ship a
guessed-at version it is left out; it can be added once transcribed from a clean source.
"""

from .symbols import SCHWA
from .table import Program, alias, m_function


_S = SCHWA


def library() -> Program:
    """Return a fresh :class:`Program` holding the full standard m-function library."""
    return Program(
        # --- f: find the leftmost α; → ℭ if found, → 𝔅 if absent --------------------
        m_function('f', 'ℭ', '𝔅', 'α')
        .when(_S)
        .left()
        .goto('f1(ℭ, 𝔅, α)')
        .when_not(_S)
        .left()
        .goto('f(ℭ, 𝔅, α)')
        .when_blank()
        .left()
        .goto('f(ℭ, 𝔅, α)'),
        m_function('f1', 'ℭ', '𝔅', 'α')
        .when('α')
        .goto('ℭ')
        .when_not('α')
        .right()
        .goto('f1(ℭ, 𝔅, α)')
        .when_blank()
        .right()
        .goto('f2(ℭ, 𝔅, α)'),
        m_function('f2', 'ℭ', '𝔅', 'α')
        .when('α')
        .goto('ℭ')
        .when_not('α')
        .right()
        .goto('f1(ℭ, 𝔅, α)')
        .when_blank()
        .right()
        .goto('𝔅'),
        # --- l / r: move once and continue ------------------------------------------
        m_function('l', 'ℭ').always().left().goto('ℭ'),
        m_function('r', 'ℭ').always().right().goto('ℭ'),
        # --- f' / f'': find α then step left / right --------------------------------
        alias('fl', 'ℭ', '𝔅', 'α', body='f(l(ℭ), 𝔅, α)'),
        alias('fr', 'ℭ', '𝔅', 'α', body='f(r(ℭ), 𝔅, α)'),
        # --- e: erase the first / every α -------------------------------------------
        alias('e', 'ℭ', '𝔅', 'α', body='f(e1(ℭ, 𝔅, α), 𝔅, α)'),
        m_function('e1', 'ℭ', '𝔅', 'α').always().erase().goto('ℭ'),
        alias('e', '𝔅', 'α', body='e(e(𝔅, α), 𝔅, α)'),
        # --- pe: print β on the first blank at the end ------------------------------
        alias('pe', 'ℭ', 'β', body=f'f(pe1(ℭ, β), ℭ, {_S})'),
        m_function('pe1', 'ℭ', 'β').when_any().right(2).goto('pe1(ℭ, β)').when_blank().write('β').goto('ℭ'),
        # --- c: copy the first α-marked symbol to the end ---------------------------
        alias('c', 'ℭ', '𝔅', 'α', body='fl(c1(ℭ), 𝔅, α)'),
        m_function('c1', 'ℭ').when('β').goto('pe(ℭ, β)'),
        # --- ce: copy then erase the marker -----------------------------------------
        alias('ce', 'ℭ', '𝔅', 'α', body='c(e(ℭ, 𝔅, α), 𝔅, α)'),
        alias('ce', '𝔅', 'α', body='ce(ce(𝔅, α), 𝔅, α)'),
        alias('ce2', '𝔅', 'α', 'β', body='ce(ce(𝔅, β), α)'),
        alias('ce3', '𝔅', 'α', 'β', 'γ', body='ce(ce2(𝔅, β, γ), α)'),
        alias('ce4', '𝔅', 'α', 'β', 'γ', 'δ', body='ce(ce3(𝔅, β, γ, δ), α)'),
        alias('ce5', '𝔅', 'α', 'β', 'γ', 'δ', 'ε', body='ce(ce4(𝔅, β, γ, δ, ε), α)'),
        # --- re: replace the first / every α by β -----------------------------------
        alias('re', 'ℭ', '𝔅', 'α', 'β', body='f(re1(ℭ, 𝔅, α, β), 𝔅, α)'),
        m_function('re1', 'ℭ', '𝔅', 'α', 'β').always().erase().write('β').goto('ℭ'),
        alias('re', '𝔅', 'α', 'β', body='re(re(𝔅, α, β), 𝔅, α, β)'),
        # --- cp / cpe: compare the first α and the first β --------------------------
        alias('cp', 'ℭ', '𝔄', 'α', 'β', body='fl(cp1(ℭ, 𝔄, β), f(𝔄, ℭ, β), α)'),
        m_function('cp1', 'ℭ', '𝔄', 'β').when('γ').goto('fl(cp2(ℭ, 𝔄, γ), 𝔄, β)'),
        m_function('cp2', 'ℭ', '𝔄', 'γ').when('γ').goto('ℭ').when_any().goto('𝔄'),
        alias('cpe', 'ℭ', '𝔄', 'α', 'β', body='cp(e(e(ℭ, ℭ, β), ℭ, α), 𝔄, α, β)'),
        # --- q: find the end of the tape / the rightmost α --------------------------
        m_function('q', 'ℭ').when_any().right().goto('q(ℭ)').when_blank().right().goto('q1(ℭ)'),
        m_function('q1', 'ℭ').when_any().right().goto('q(ℭ)').when_blank().goto('ℭ'),
        alias('q', 'ℭ', 'α', body='q(q1(ℭ, α))'),
        m_function('q1', 'ℭ', 'α')
        .when('α')
        .goto('ℭ')
        .when_not('α')
        .left()
        .goto('q1(ℭ, α)')
        .when_blank()
        .left()
        .goto('q1(ℭ, α)'),
    )
