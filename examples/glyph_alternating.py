"""A machine written in Turing's own glyphs: Fraktur m-config variables, Greek symbol vars.

It computes the alternating sequence 0101... like Machine I, but instead of four bespoke
states it composes two reusable parametrized m-functions:

* ``emit(ℭ, β)`` -- print the symbol ``β`` on the current square, step right, then → ``ℭ``;
* ``skip(ℭ)``    -- step right (leaving the square blank), then → ``ℭ``.

``ℭ`` is a Fraktur capital (an m-configuration variable); ``β`` is a Greek letter (a symbol
variable). The four aliases below thread them into the 0, _, 1, _ cycle.
"""

from turing_machine import Machine, Program, Tape, alias, m_function


M = Program(
    m_function('emit', 'ℭ', 'β').always().write('β').right().goto('ℭ'),
    m_function('skip', 'ℭ').always().right().goto('ℭ'),
    alias('a', body='emit(b, 0)'),
    alias('b', body='skip(c)'),
    alias('c', body='emit(d, 1)'),
    alias('d', body='skip(a)'),
)
START = 'a'


if __name__ == '__main__':
    print(Machine(M, start=START, tape=Tape.blank()).run(figures=10))
