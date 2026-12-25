@Hybrid @Security @Resiliency
Feature: API-UI Hybrid Resiliency Loop
  As a Logistics Operations Manager
  I want to programmatically seed user data via the backend API and authenticate via the UI
  So that I can efficiently test account form validation and client-side guardrails under invalid input

  Scenario: Authenticated user account form negative validation and request blocking
    Given a new user profile has been created via the backend API
    And the user is logged into the application via the UI with those credentials
    When the user navigates to the "My Profile" page
    And the user clears the required "Phone" field
    And the user enters a new password below the minimum length in the "Change Password" form
    And the user attempts to submit the changes
    Then the UI should display active field validation errors
    And the update request should be blocked from reaching the backend API
    And the application should remain stable with no unhandled console errors