"""Turing's second example machine (§3): computes 001011011101111011111...

Five m-configurations (b, o, q, p, f) over symbols ə, x, 0, 1. Figures live on alternate
squares; the marker x keeps the place and the ə ə pair marks the left end. This is written
directly with states (no m-functions); the standard library reproduces the same primitives.
"""

from turing_machine import SCHWA, Machine, Program, Tape, m_function


S = SCHWA

M = Program(
    m_function('b').when_blank().write(S).right().write(S).right().write('0').right(2).write('0').left(2).goto('o'),
    m_function('o').when('1').right().write('x').left(3).goto('o').when('0').goto('q'),
    m_function('q').when_any().right(2).goto('q').when_blank().write('1').left().goto('p'),
    m_function('p').when('x').erase().right().goto('q').when(S).right().goto('f').when_blank().left(2).goto('p'),
    m_function('f').when_any().right(2).goto('f').when_blank().write('0').left(2).goto('o'),
)
START = 'b'


if __name__ == '__main__':
    print(Machine(M, start=START, tape=Tape.blank()).run(figures=15))
