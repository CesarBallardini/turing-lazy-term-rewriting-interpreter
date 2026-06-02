Feature: Machines stop cleanly when no instruction applies
  A Turing machine has no next move when its configuration is undefined; the interpreter
  reports this rather than hanging.

  Scenario: An unknown m-configuration leaves the machine stuck
    Given the tape "." with the head on square 0
    When I run the library m-function "undefined_state"
    Then the machine gets stuck
