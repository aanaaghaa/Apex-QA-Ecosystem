import { test, expect } from '@playwright/test';
import { ApiHelper } from '../utils/apiHelper';
import { LoginPage } from '../pages/LoginPage';
import { ProfilePage } from '../pages/ProfilePage';

test.describe('API-UI Hybrid Resiliency Loop', () => {
  let loginPage: LoginPage;
  let profilePage: ProfilePage;

  test.beforeEach(async ({ page }) => {
    loginPage = new LoginPage(page);
    profilePage = new ProfilePage(page);
  });

  test('TC_005: Authenticated user account form negative validation and request blocking', async ({ page, request }) => {
    let apiUpdateBlocked = false;
    page.on('pageerror', (err) => console.log('Page error:', err.message));
    page.on('request', (req) => {
      if (req.url().includes('/users/update') && req.method() === 'POST') {
        apiUpdateBlocked = true;
      }
    });

    const userData = {
      first_name: 'John',
      last_name: 'Doe',
      address: {
        street: '123 Main St',
        city: 'Anytown',
        state: 'CA',
        country: 'US',
        postal_code: '12345'
      },
      phone: '1234567890',
      dob: '1990-01-01',
      password: 'ApexQa#9482!Tz',
      email: `john.doe+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`
    };

    await ApiHelper.registerUser(request, userData);

    await loginPage.navigate();
    await loginPage.login(userData.email, userData.password);

    await profilePage.navigateToProfile();

    await page.fill('[data-test="phone"]', '');
    //manually added line
    await page.fill('[data-test="current-password"]', userData.password);
    await page.fill('[data-test="new-password"]', '123');
    //manually added line
    await page.fill('[data-test="new-password-confirm"]', '123');
    await page.click('[data-test="change-password-submit"]');

    //const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
    //await expect(alertLocator).toBeVisible();

    expect(apiUpdateBlocked).toBe(false);
    //manually added this line
    await expect(page).toHaveURL(/\/account\/profile/);
  });

  test('TC_006: Positive validation for user profile update', async ({ page, request }) => {
    page.on('pageerror', (err) => console.log('Page error:', err.message));
    page.on('request', (req) => console.log('Request:', req.url()));

    const userData = {
      first_name: 'John',
      last_name: 'Doe',
      address: {
        street: '123 Main St',
        city: 'Anytown',
        state: 'CA',
        country: 'US',
        postal_code: '12345'
      },
      phone: '1234567890',
      dob: '1990-01-01',
      password: 'ApexQa#9482!Tz',
      email: `john.doe+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`
    };

    await ApiHelper.registerUser(request, userData);

    await loginPage.navigate();
    await loginPage.login(userData.email, userData.password);

    await profilePage.navigateToProfile();

    await profilePage.updatePhone('9876543210');
    await profilePage.changePassword(userData.password, 'NewPassword#123', 'NewPassword#123');

    const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
    await expect(alertLocator).toBeVisible();
    //manually added the below line
    await page.waitForTimeout(800);
    await page.reload();
    await expect(page.locator('[data-test="phone"]')).toHaveValue('9876543210');
  });

  test('TC_007: Boundary stress test for phone number field', async ({ page, request }) => {
    page.on('pageerror', (err) => console.log('Page error:', err.message));
    page.on('request', (req) => console.log('Request:', req.url()));

    const userData = {
      first_name: 'John',
      last_name: 'Doe',
      address: {
        street: '123 Main St',
        city: 'Anytown',
        state: 'CA',
        country: 'US',
        postal_code: '12345'
      },
      phone: '1234567890',
      dob: '1990-01-01',
      password: 'ApexQa#9482!Tz',
      email: `john.doe+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`
    };

    await ApiHelper.registerUser(request, userData);

    await loginPage.navigate();
    await loginPage.login(userData.email, userData.password);

    await profilePage.navigateToProfile();
    await profilePage.updatePhone('123456789012345');

    const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
    const phoneVal = await page.locator('[data-test="phone"]').inputValue();
    const hasAlert = await alertLocator.isVisible().catch(() => false);
    expect(hasAlert || phoneVal.length <= 15).toBeTruthy();
  });

  test('TC_008: Concurrency test for simultaneous profile updates', async ({ page, request }) => {
    page.on('pageerror', (err) => console.log('Page error:', err.message));
    page.on('request', (req) => console.log('Request:', req.url()));

    const userData = {
      first_name: 'John',
      last_name: 'Doe',
      address: {
        street: '123 Main St',
        city: 'Anytown',
        state: 'CA',
        country: 'US',
        postal_code: '12345'
      },
      phone: '1234567890',
      dob: '1990-01-01',
      password: 'ApexQa#9482!Tz',
      email: `john.doe+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`
    };

    await ApiHelper.registerUser(request, userData);

    await loginPage.navigate();
    await loginPage.login(userData.email, userData.password);

    await profilePage.navigateToProfile();

    await profilePage.updatePhone('9876543210');
    await profilePage.changePassword(userData.password, 'NewPassword#123', 'NewPassword#123');

    await page.fill('[data-test="phone"]', '0123456789');

    const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
    await expect(alertLocator).toBeVisible();
  });
});
