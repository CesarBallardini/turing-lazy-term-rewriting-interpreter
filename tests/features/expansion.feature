Feature: A machine and its ground expansion compute the same sequence
  Expanding the m-functions away (Turing's "complete table") must not change behaviour.

  Scenario: Machine II expands to an equivalent flat machine
    Given the example machine "machine_ii"
    When it is expanded to a ground complete table
    Then the expansion computes the same first 15 figures
