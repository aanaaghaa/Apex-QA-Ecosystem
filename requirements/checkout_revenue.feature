  @CriticalPath @Concurrency @Regression
Feature: Guest Multi-Item Checkout and Cart Concurrency
  Scenario: Guest user performs multi-item purchase with high-frequency cart mutations and grand total math verification
    Given an unauthenticated guest user is on the Toolshop home page
    When the user filters the product catalog by category "Power Tools"
    And the user selects "Cordless Drill" and adds it to the cart
    And the user navigates to the checkout cart page
    And the user rapidly updates the quantity input from "1" to "2" and immediately to "5"
    And the user returns to the home page and adds "Hammer" to the cart
    And the user proceeds through the checkout wizard using "Continue as Guest" with valid shipping details
    And the user selects "Bank Transfer" as the payment method
    And the user submits the final order
    Then the cart should reflect quantity "5" without race-condition errors
    And the "Cordless Drill" line item subtotal should equal "Unit Price x 5"
    And the Grand Total should equal the sum of all line item subtotals
    And the confirmation screen should display a unique Invoice Number
