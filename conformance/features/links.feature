# A comment: When receiving 'page' event 'comment.json'
@tagged
Feature: Links
  Some description mentioning Then 'page' equals asset 'description.json'.

  Background:
    Given a running server

  Scenario: Events and responses
    When receiving 'page' update event 'existing.json'
    And receiving 'page' update event 'failing.json' 'failed'
    And receiving 'page' event 'generic.json'
    Then 'page' equals asset 'page.json'
    And 'page' equals asset 'missing.json'
    But 'page' equals asset 'shadowed.json'

  @another-tag
  Scenario: Keywords, doc strings and non-matching steps
    Given a running server with config:
      """
      When receiving 'page' event 'inside-doc-string.json'
      """
    And a regex step with 3 items
    And any keyword reads 'readme.txt'
    When any keyword reads 'readme.txt'
    Then nothing at all is ignored
    And any keyword reads "double-quoted.txt"
    Given a running server with config:
      """
      Then 'page' equals asset 'inside-second-doc-string.json'
      """
    Then 'page' equals asset "Grüße.json"

  Scenario:   Spaces, Commas,   and CAPS   
    When receiving 'page' event 'spaces.json'
