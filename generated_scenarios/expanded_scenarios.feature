
Feature: Guest Multi-Item Checkout and Cart Concurrency

  [TC_001] (Positive_E2E) Scenario: Positive E2E: Guest Multi-Item Checkout with Cart Concurrency
  Pages: home -> category_power_tools -> checkout
    Given [home]: an unauthenticated guest user is on the Toolshop home page | Locator: ``
    When [category_power_tools]: the user filters the product catalog by category "Power Tools" | Locator: ``
    And [category_power_tools]: the user selects "Cordless Drill" and adds it to the cart | Locator: `[data-test='product-01M6H557C8YJH39707C888KKFX']`
    And [checkout]: the user navigates to the checkout cart page | Locator: `[data-test='nav-cart']`
    And [checkout]: the user rapidly updates the quantity input from "1" to "2" and immediately to "5" | Locator: `[data-test='product-quantity']` | Data: `5`
    And [home]: the user returns to the home page and adds "Hammer" to the cart | Locator: `[data-test='product-01M6H557AV4V7JXRQYTBQJN63H']`
    And [checkout]: User clicks wizard progression button 'proceed-1' | Locator: `[data-test='proceed-1']`
    And [checkout]: the user proceeds through the checkout wizard using "Continue as Guest" with valid shipping details | Locator: `[data-test='guest-submit']` | Data: `{"guest-email":"guest@example.com","guest-first-name":"John","guest-last-name":"Doe"}`
    And [checkout]: User clicks wizard progression button 'proceed-3' | Locator: `[data-test='proceed-3']`
    And [checkout]: the user selects "Bank Transfer" as the payment method | Locator: `[data-test='payment-method']` | Data: `{"payment-method":"Bank Transfer"}`
    And [checkout]: the user submits the final order | Locator: `[data-test='finish']`
    Then [checkout]: the cart should reflect quantity "5" without race-condition errors | Locator: ``
    And [checkout]: the "Cordless Drill" line item subtotal should equal "Unit Price x 5" | Locator: `` | Data: `"$14.15 x 5 = $70.75"`
    And [checkout]: the Grand Total should equal the sum of all line item subtotals | Locator: `` | Data: `"$70.75 + $73.59 = $144.34"`
    And [checkout]: the confirmation screen should display a unique Invoice Number | Locator: `` | Data: `"Invoice Number: 123456"`

  [TC_002] (Negative_Validation) Scenario: Negative Validation: Guest Checkout with Invalid Shipping Details
  Pages: home -> category_power_tools -> checkout
    Given [home]: an unauthenticated guest user is on the Toolshop home page | Locator: ``
    When [category_power_tools]: the user filters the product catalog by category "Power Tools" | Locator: ``
    And [category_power_tools]: the user selects "Cordless Drill" and adds it to the cart | Locator: `[data-test='product-01M6H557C8YJH39707C888KKFX']`
    And [checkout]: the user navigates to the checkout cart page | Locator: `[data-test='nav-cart']`
    And [checkout]: the user rapidly updates the quantity input from "1" to "2" and immediately to "5" | Locator: `[data-test='product-quantity']` | Data: `5`
    And [home]: the user returns to the home page and adds "Hammer" to the cart | Locator: `[data-test='product-01M6H557AV4V7JXRQYTBQJN63H']`
    And [checkout]: User clicks wizard progression button 'proceed-1' | Locator: `[data-test='proceed-1']`
    And [checkout]: the user proceeds through the checkout wizard using "Continue as Guest" with invalid shipping details | Locator: `[data-test='guest-submit']` | Data: `{"guest-email":"invalid-email","guest-first-name":"","guest-last-name":""}`
    Then [checkout]: the user should see an error message for invalid shipping details | Locator: `` | Data: `"Please enter a valid email address and complete all required fields."`
    And [checkout]: User clicks wizard progression button 'proceed-3' | Locator: `[data-test='proceed-3']`

  [TC_003] (Boundary_Stress) Scenario: Boundary Stress: Guest Checkout with Maximum Quantity
  Pages: home -> category_power_tools -> checkout
    Given [home]: an unauthenticated guest user is on the Toolshop home page | Locator: ``
    When [category_power_tools]: the user filters the product catalog by category "Power Tools" | Locator: ``
    And [category_power_tools]: the user selects "Cordless Drill" and adds it to the cart | Locator: `[data-test='product-01M6H557C8YJH39707C888KKFX']`
    And [checkout]: the user navigates to the checkout cart page | Locator: `[data-test='nav-cart']`
    And [checkout]: the user updates the quantity input to the maximum allowed quantity | Locator: `[data-test='product-quantity']` | Data: `100`
    And [home]: the user returns to the home page and adds "Hammer" to the cart | Locator: `[data-test='product-01M6H557AV4V7JXRQYTBQJN63H']`
    And [checkout]: User clicks wizard progression button 'proceed-1' | Locator: `[data-test='proceed-1']`
    And [checkout]: the user proceeds through the checkout wizard using "Continue as Guest" with valid shipping details | Locator: `[data-test='guest-submit']` | Data: `{"guest-email":"guest@example.com","guest-first-name":"John","guest-last-name":"Doe"}`
    And [checkout]: User clicks wizard progression button 'proceed-3' | Locator: `[data-test='proceed-3']`
    And [checkout]: the user selects "Bank Transfer" as the payment method | Locator: `[data-test='payment-method']` | Data: `{"payment-method":"Bank Transfer"}`
    And [checkout]: the user submits the final order | Locator: `[data-test='finish']`
    Then [checkout]: the cart should reflect quantity "100" without race-condition errors | Locator: ``
    And [checkout]: the "Cordless Drill" line item subtotal should equal "Unit Price x 100" | Locator: `` | Data: `"$14.15 x 100 = $1415.00"`
    And [checkout]: the Grand Total should equal the sum of all line item subtotals | Locator: `` | Data: `"$1415.00 + $73.59 = $1488.59"`
    And [checkout]: the confirmation screen should display a unique Invoice Number | Locator: `` | Data: `"Invoice Number: 123456"`

  [TC_004] (API_UI_Hybrid) Scenario: Concurrency: Rapid Cart Mutations and Checkout
  Pages: home -> category_power_tools -> checkout
    Given [home]: an unauthenticated guest user is on the Toolshop home page | Locator: ``
    When [category_power_tools]: the user filters the product catalog by category "Power Tools" | Locator: ``
    And [category_power_tools]: the user selects "Cordless Drill" and adds it to the cart | Locator: `[data-test='product-01M6H557C8YJH39707C888KKFX']`
    And [checkout]: the user navigates to the checkout cart page | Locator: `[data-test='nav-cart']`
    And [checkout]: the user rapidly updates the quantity input from "1" to "2" and immediately to "5" | Locator: `[data-test='product-quantity']` | Data: `5`
    And [home]: the user returns to the home page and adds "Hammer" to the cart | Locator: `[data-test='product-01M6H557AV4V7JXRQYTBQJN63H']`
    And [checkout]: User clicks wizard progression button 'proceed-1' | Locator: `[data-test='proceed-1']`
    And [checkout]: the user proceeds through the checkout wizard using "Continue as Guest" with valid shipping details | Locator: `[data-test='guest-submit']` | Data: `{"guest-email":"guest@example.com","guest-first-name":"John","guest-last-name":"Doe"}`
    And [checkout]: User clicks wizard progression button 'proceed-3' | Locator: `[data-test='proceed-3']`
    And [checkout]: the user selects "Bank Transfer" as the payment method | Locator: `[data-test='payment-method']` | Data: `{"payment-method":"Bank Transfer"}`
    And [checkout]: the user submits the final order | Locator: `[data-test='finish']`
    Then [checkout]: the cart should reflect quantity "5" without race-condition errors | Locator: ``
    And [checkout]: the "Cordless Drill" line item subtotal should equal "Unit Price x 5" | Locator: `` | Data: `"$14.15 x 5 = $70.75"`
    And [checkout]: the Grand Total should equal the sum of all line item subtotals | Locator: `` | Data: `"$70.75 + $73.59 = $144.34"`
    And [checkout]: the confirmation screen should display a unique Invoice Number | Locator: `` | Data: `"Invoice Number: 123456"`


Feature: API-UI Hybrid Resiliency Loop

  [TC_005] (Negative_Validation) Scenario: Authenticated user account form negative validation and request blocking
  Pages: api_backend -> auth_login -> account_profile
    Given [api_backend]: A new user profile has been created via the backend API | Locator: `POST /users/register` | Data: `{"first_name":"John","last_name":"Doe","address":{"street":"123 Main St","city":"Anytown","state":"CA","country":"US","postal_code":"12345"},"phone":"1234567890","dob":"1990-01-01","password":"ApexQa#9482!Tz","email":"john.doe@example.com"}`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='email']` | Data: `john.doe@example.com`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='password']` | Data: `ApexQa#9482!Tz`
    And [auth_login]: The user submits the login form | Locator: `[data-test='login-submit']`
    When [account_profile]: The user navigates to the 'My Profile' page | Locator: `[data-test='nav-my-profile']`
    And [account_profile]: The user clears the required 'Phone' field | Locator: `[data-test='phone']`
    And [account_profile]: The user enters a new password below the minimum length in the 'Change Password' form | Locator: `[data-test='new-password']` | Data: `123`
    And [account_profile]: The user attempts to submit the changes | Locator: `[data-test='change-password-submit']`
    Then [account_profile]: The UI should display active field validation errors | Locator: `` | Data: `Password must be at least 8 characters long.`
    And [api_backend]: The update request should be blocked from reaching the backend API | Locator: `POST /users/update`
    And [account_profile]: The application should remain stable with no unhandled console errors | Locator: ``

  [TC_006] (Positive_E2E) Scenario: Positive validation for user profile update
  Pages: api_backend -> auth_login -> account_profile
    Given [api_backend]: A new user profile has been created via the backend API | Locator: `POST /users/register` | Data: `{"first_name":"John","last_name":"Doe","address":{"street":"123 Main St","city":"Anytown","state":"CA","country":"US","postal_code":"12345"},"phone":"1234567890","dob":"1990-01-01","password":"ApexQa#9482!Tz","email":"john.doe@example.com"}`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='email']` | Data: `john.doe@example.com`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='password']` | Data: `ApexQa#9482!Tz`
    And [auth_login]: The user submits the login form | Locator: `[data-test='login-submit']`
    When [account_profile]: The user navigates to the 'My Profile' page | Locator: `[data-test='nav-my-profile']`
    And [account_profile]: The user updates the 'Phone' field with a valid number | Locator: `[data-test='phone']` | Data: `9876543210`
    And [account_profile]: The user enters a valid new password in the 'Change Password' form | Locator: `[data-test='new-password']` | Data: `NewPassword#123`
    And [account_profile]: The user confirms the new password | Locator: `[data-test='new-password-confirm']` | Data: `NewPassword#123`
    And [account_profile]: The user submits the changes | Locator: `[data-test='change-password-submit']`
    Then [account_profile]: The UI should display a success message | Locator: `` | Data: `Profile updated successfully.`

  [TC_007] (Boundary_Stress) Scenario: Boundary stress test for phone number field
  Pages: api_backend -> auth_login -> account_profile
    Given [api_backend]: A new user profile has been created via the backend API | Locator: `POST /users/register` | Data: `{"first_name":"John","last_name":"Doe","address":{"street":"123 Main St","city":"Anytown","state":"CA","country":"US","postal_code":"12345"},"phone":"1234567890","dob":"1990-01-01","password":"ApexQa#9482!Tz","email":"john.doe@example.com"}`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='email']` | Data: `john.doe@example.com`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='password']` | Data: `ApexQa#9482!Tz`
    And [auth_login]: The user submits the login form | Locator: `[data-test='login-submit']`
    When [account_profile]: The user navigates to the 'My Profile' page | Locator: `[data-test='nav-my-profile']`
    And [account_profile]: The user enters a phone number with maximum length | Locator: `[data-test='phone']` | Data: `123456789012345`
    And [account_profile]: The user submits the changes | Locator: `[data-test='change-password-submit']`
    Then [account_profile]: The UI should display active field validation errors | Locator: `` | Data: `Phone number must be 10 digits long.`

  [TC_008] (Concurrency) Scenario: Concurrency test for simultaneous profile updates
  Pages: api_backend -> auth_login -> account_profile
    Given [api_backend]: A new user profile has been created via the backend API | Locator: `POST /users/register` | Data: `{"first_name":"John","last_name":"Doe","address":{"street":"123 Main St","city":"Anytown","state":"CA","country":"US","postal_code":"12345"},"phone":"1234567890","dob":"1990-01-01","password":"ApexQa#9482!Tz","email":"john.doe@example.com"}`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='email']` | Data: `john.doe@example.com`
    And [auth_login]: The user is logged into the application via the UI with those credentials | Locator: `[data-test='password']` | Data: `ApexQa#9482!Tz`
    And [auth_login]: The user submits the login form | Locator: `[data-test='login-submit']`
    When [account_profile]: The user navigates to the 'My Profile' page | Locator: `[data-test='nav-my-profile']`
    And [account_profile]: The user updates the 'Phone' field with a valid number | Locator: `[data-test='phone']` | Data: `9876543210`
    And [account_profile]: The user enters a valid new password in the 'Change Password' form | Locator: `[data-test='new-password']` | Data: `NewPassword#123`
    And [account_profile]: The user confirms the new password | Locator: `[data-test='new-password-confirm']` | Data: `NewPassword#123`
    And [account_profile]: The user submits the changes | Locator: `[data-test='change-password-submit']`
    And [account_profile]: Simultaneously, another instance of the user updates the 'Phone' field with a different number | Locator: `[data-test='phone']` | Data: `0123456789`
    Then [account_profile]: The UI should display a success message for the first update | Locator: `` | Data: `Profile updated successfully.`
    And [account_profile]: The UI should display an error message for the second update | Locator: `` | Data: `Profile update failed due to concurrent modification.`
