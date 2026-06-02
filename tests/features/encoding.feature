Feature: Standard Description and Description Number (§5)
  A machine can be encoded into its Standard Description over the alphabet A C D L R N ;
  and then into the Description Number integer.

  Scenario: Machine I matches the description number from the paper
    Given the example machine "machine_i"
    Then its standard description is "DADDCRDAA;DAADDRDAAA;DAAADDCCRDAAAA;DAAAADDRDA;"
    And its description number is "31332531173113353111731113322531111731111335317"

  # The Description Number is exactly the Standard Description under the fixed map
  # A→1 C→2 D→3 L→4 R→5 N→6 ;→7, so the two encodings round-trip into each other.
  Scenario Outline: the Standard Description and Description Number round-trip
    Given the example machine "<machine>"
    Then mapping its standard description to digits yields its description number
    And mapping its description number back to letters yields its standard description

    Examples:
      | machine           |
      | machine_i         |
      | machine_ii        |
      | glyph_alternating |
