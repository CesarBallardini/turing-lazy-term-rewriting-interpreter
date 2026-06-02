Feature: Only 0 and 1 make up the computed sequence
  A machine prints markers and scratch symbols on the tape, but Turing's "figures" — the
  computed sequence — are only the 0s and 1s, in the order they are first printed.

  Scenario: marker symbols never appear in the output
    Given the example machine "machine_ii"
    When it runs for 15 figures
    Then the computed sequence uses only the digits 0 and 1
