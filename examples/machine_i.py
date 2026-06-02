"""Turing's first example machine (§3): computes the sequence 0101010101...

Renamed to the q1..q4 standard form of §5; every move acts on a blank square, printing
0, blank, 1, blank, ... on successive squares.
"""

from turing_machine import Machine, Program, Tape, m_function


M = Program(
    m_function('q1').when_blank().write('0').right().goto('q2'),
    m_function('q2').when_blank().erase().right().goto('q3'),
    m_function('q3').when_blank().write('1').right().goto('q4'),
    m_function('q4').when_blank().erase().right().goto('q1'),
)
START = 'q1'


if __name__ == '__main__':
    print(Machine(M, start=START, tape=Tape.blank()).run(figures=10))
