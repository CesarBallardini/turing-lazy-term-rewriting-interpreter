Feature: The turing command line runs and inspects machines
  The `turing` CLI exposes the library through run / encode / expand / library sub-commands.

  Scenario: run prints the computed sequence
    When I run "run examples.machine_ii --figures 15"
    Then the output is "001011011101111"

  Scenario: run honours a start override
    When I run "run examples.machine_i --figures 4 --start q3"
    Then the output is "1010"

  Scenario: encode prints the Description Number
    When I run "encode examples.machine_i --dn"
    Then the output is "31332531173113353111731113322531111731111335317"

  Scenario: expand reports the size of the ground table
    When I run "expand examples.machine_i"
    Then the output contains "4 m-configurations, 4 instructions"

  Scenario: library lists the standard m-functions
    When I run "library"
    Then the output contains "f/3"

  Scenario: run --trace shows each step and then the result
    When I run "run examples.machine_i --figures 2 --trace"
    Then the last output line is "01"
    And the output has more than 2 lines
