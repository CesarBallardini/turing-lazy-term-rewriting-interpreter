Feature: A machine computes the same sequence however its variables are spelled
  An m-configuration variable may be an ASCII capital (B) or a Fraktur capital (𝔅); a symbol
  variable may be a spelled Greek name (beta) or a glyph (β). The choice never changes
  behaviour.

  Scenario Outline: ASCII and glyph spellings agree
    Given the alternating machine with m-config variable "<cap>" and symbol variable "<sym>"
    When it runs for 10 figures
    Then the computed sequence is "0101010101"

    Examples:
      | cap | sym  |
      | B   | beta |
      | 𝔅   | β    |
      | B   | β    |
      | 𝔅   | beta |
