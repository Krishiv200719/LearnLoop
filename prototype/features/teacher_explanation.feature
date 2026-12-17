Feature: Explaining difficulty changes to teachers and parents
  So that teachers can trust LearnLoop and parents understand it,
  every change in question difficulty comes with a clear reason.

  Background:
    Given Asha is a student in Ms. Rao's class

  Scenario: Difficulty goes up after three correct answers
    Given Asha is working at level 4
    When Asha answers 3 questions correctly in a row
    Then Asha's level should be 5
    And Ms. Rao should see "Level 4 → 5"
    And Asha's parent should read "Asha answered 3 questions correctly in a row, so difficulty went up from level 4 to level 5."

  Scenario: Difficulty goes down after two wrong answers
    Given Asha is working at level 4
    When Asha answers 2 questions incorrectly in a row
    Then Asha's level should be 3
    And Asha's parent should read "to rebuild confidence"

  Scenario: Skipped questions do not count
    Given Asha is working at level 4
    When Asha answers 2 questions correctly in a row
    And Asha skips a question
    And Asha answers 1 question correctly
    Then Asha's level should be 5
    And Ms. Rao should see attempts "#1, #2, #4" as the reason

  Scenario: A student already at the top level
    Given Asha is working at level 8
    When Asha answers 3 questions correctly in a row
    Then Asha's level should be 8
    And Asha's parent should read "already at the highest level (8)"

  Scenario: A student already at the bottom level
    Given Asha is working at level 1
    When Asha answers 2 questions incorrectly in a row
    Then Asha's level should be 1
    And Ms. Rao should see "Level stays at 1"

  Scenario: A teacher checks every level change by hand
    Given Asha is working at level 4
    When Asha completes a test of 40 mixed answers
    Then every level change has a decision record
    And working through the answer list by hand gives the same levels LearnLoop showed

  Scenario Outline: Parent explanations use no technical words
    Given Asha is working at level <start>
    When Asha answers <count> questions <how> in a row
    Then Asha's parent explanation should not contain the word "<word>"

    Examples:
      | start | count | how         | word      |
      | 4     | 3     | correctly   | algorithm |
      | 4     | 2     | incorrectly | streak    |
      | 8     | 3     | correctly   | threshold |
      | 1     | 2     | incorrectly | streak    |
