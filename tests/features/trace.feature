Feature: Tracing renders the tape with the scanned square marked
  A --trace run prints, for each step, the m-configuration it is in and a window of the tape
  with the scanned square shown in brackets; the computed sequence is printed at the end.

  Scenario: each traced step shows a bracketed head over the written tape
    When I run "run examples.machine_i --figures 3 --trace"
    Then every traced tape window marks exactly one square with brackets
    And some traced tape window shows the figures "0" and "1" written on the tape
    And the last output line is "010"
