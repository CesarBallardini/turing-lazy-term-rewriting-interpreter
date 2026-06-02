Feature: The standard m-function library manipulates marked symbols
  Tapes are written as space-separated squares ("." is a blank) on Turing's alternate-square
  layout: figures on even squares, markers on the interleaving odd squares.

  Scenario: f finds the leftmost occurrence of a symbol
    Given the tape "ə a x b" with the head on square 3
    When I run the library m-function "f(halt, missing, x)"
    Then the head rests on square 2

  Scenario: f reports the absence of a symbol
    Given the tape "ə a b" with the head on square 2
    When I run the library m-function "f(found, halt, x)"
    Then the machine reaches m-configuration "halt"

  Scenario: e erases the first marked symbol
    Given the tape "ə a x b" with the head on square 3
    When I run the library m-function "e(halt, missing, x)"
    Then no square holds "x"

  Scenario: c copies the marked figure to the end
    Given the tape "ə . 1 x" with the head on square 0
    When I run the library m-function "c(halt, missing, x)"
    Then square 4 holds "1"

  Scenario: ce copies and erases every marked figure
    Given the tape "ə . 1 a 0 a" with the head on square 0
    When I run the library m-function "ce(halt, a)"
    Then square 6 holds "1"
    And square 8 holds "0"
    And no square holds "a"

  Scenario Outline: cp compares two marked figures
    Given the tape "ə . <left> a <right> b" with the head on square 0
    When I run the library m-function "cp(<equal>, <unequal>, a, b)"
    Then the machine reaches m-configuration "halt"

    Examples:
      | left | right | equal | unequal |
      | 1    | 1     | halt  | no      |
      | 1    | 0     | yes   | halt    |

  Scenario: cpe erases both markers when the figures match
    Given the tape "ə . 1 a 1 b" with the head on square 0
    When I run the library m-function "cpe(halt, mismatch, a, b)"
    Then no square holds "a"
    And no square holds "b"
    And square 2 holds "1"
