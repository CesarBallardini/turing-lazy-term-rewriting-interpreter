Feature: Machine II computes increasing runs of ones
  Turing's second example (§3) uses markers on alternate squares to print 0, then 0 1,
  then 0 1 1, ... giving the sequence 001011011101111...

  Scenario: The first fifteen figures
    Given the example machine "machine_ii"
    When it runs for 15 figures
    Then the computed sequence is "001011011101111"
