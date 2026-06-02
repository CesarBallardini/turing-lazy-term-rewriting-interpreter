Feature: Machine I computes the alternating sequence
  Turing's first example (§3) prints 0, blank, 1, blank, ... so its figure sequence
  alternates forever.

  Scenario: The first ten figures
    Given the example machine "machine_i"
    When it runs for 10 figures
    Then the computed sequence is "0101010101"
