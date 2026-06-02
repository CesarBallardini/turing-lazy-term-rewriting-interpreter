"""Core symbol vocabulary and token classification for the m-function notation.

A tape symbol is a plain :class:`str`; a blank square is represented by ``None`` at the
tape level (see :mod:`turing_machine.tape`). Tokens that appear inside term/table expressions are
classified purely by naming convention, and Turing's own glyphs are accepted alongside
ASCII spellings:

* *symbol variables* -- a small-Greek name (``alpha``, ``beta`` ...) **or** a Greek
  small-letter glyph (``α``, ``β`` ... ``ω``);
* *m-configuration variables* (the skeleton-table placeholders) -- any upper-case-initial
  token: an ASCII capital (``A``, ``B``, ``C`` ...) **or** a **capital** Fraktur /
  black-letter letter (``𝔄``, ``𝔅``, ``ℭ`` ...), which Unicode also reports as upper case;
* everything else is a **literal symbol** (``0``, ``1``, ``x``, ``ə``) or a concrete
  **m-configuration name** -- a lower-case token, whether lower-case Latin (``f``, ``q``,
  ``pe``) or **lower-case** Fraktur (``𝔣``, ``𝔮``, ``𝔟``). Names are not matched by a
  predicate; they appear as a term's head, and a bare leaf becomes an ``Atom`` whose kind
  (a 0-ary m-configuration vs. a literal symbol) is fixed by the parameter that receives it.

These tokens live inside DSL *strings*, not Python identifiers, so the Fraktur glyphs stay
distinct (no NFKC folding to ASCII).
"""

from typing import Final


type Symbol = str

SCHWA: Final = 'ə'
"""Turing's left-end marker, printed by a machine's initial m-configuration."""

GREEK_NAMES: Final[frozenset[str]] = frozenset(
    {
        'alpha',
        'beta',
        'gamma',
        'delta',
        'epsilon',
        'zeta',
        'eta',
        'theta',
        'iota',
        'kappa',
        'mu',
        'nu',
        'xi',
        'omicron',
        'rho',
        'sigma',
        'tau',
        'upsilon',
        'phi',
        'chi',
        'psi',
        'omega',
    }
)
"""Names recognised as symbol variables (Turing's small Greek letters)."""


def _is_greek_small_letter(token: str) -> bool:
    """Whether ``token`` is a single Greek small-letter glyph (α … ω, incl. final sigma)."""
    return len(token) == 1 and 'α' <= token <= 'ω'


def is_symbol_var(token: str) -> bool:
    """Return whether ``token`` denotes a symbol variable.

    Accepts a small-Greek name (``alpha``, ``beta`` ...) or a Greek small-letter glyph
    (``α``, ``β`` ...).
    """
    return token in GREEK_NAMES or _is_greek_small_letter(token)


def is_m_config_var(token: str) -> bool:
    """Return whether ``token`` denotes an m-configuration variable.

    True for any upper-case-initial token: an ASCII capital (``C``) or a Fraktur /
    black-letter capital (``ℭ``, ``𝔅``), both of which ``str.isupper`` reports as upper case.
    """
    return token[:1].isupper()
