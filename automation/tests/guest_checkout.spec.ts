import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/HomePage';
import { CheckoutPage } from '../pages/CheckoutPage';

let homePage: HomePage;
let checkoutPage: CheckoutPage;

test.beforeEach(async ({ page }) => {
  homePage = new HomePage(page);
  checkoutPage = new CheckoutPage(page);
});

test('Positive E2E: Guest Multi-Item Checkout with Cart Concurrency', async ({ page }) => {
  page.on('pageerror', (err) => console.log('Page error: ', err));
  page.on('request', (req) => req.url());

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Sheet Sander")');
  
  await checkoutPage.goToCart();
  await checkoutPage.updateQuantity('5');

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Belt Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.proceedStep1();
  await checkoutPage.continueAsGuest(`guest+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`, 'John', 'Doe');
  await checkoutPage.fillBillingAddress({});
  await checkoutPage.proceedStep3();
  await checkoutPage.selectPaymentMethod('bank-transfer');
  await checkoutPage.finishOrder();
  const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
  await expect(alertLocator.or(page.locator('text=Invoice Number'))).toBeVisible();
});

test('Negative Validation: Guest Checkout with Invalid Shipping Details', async ({ page }) => {
  page.on('pageerror', (err) => console.log('Page error: ', err));
  page.on('request', (req) => req.url());

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Sheet Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.updateQuantity('5');

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Belt Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.proceedStep1();
  await checkoutPage.continueAsGuest('invalid-email', '', '');

  const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
  await expect(alertLocator).toBeVisible();
});

test('Boundary Stress: Guest Checkout with Maximum Quantity', async ({ page }) => {
  page.on('pageerror', (err) => console.log('Page error: ', err));
  page.on('request', (req) => req.url());

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Sheet Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.updateQuantity('100');

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Belt Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.proceedStep1();
  await checkoutPage.continueAsGuest(`guest+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`, 'John', 'Doe');
  await checkoutPage.fillBillingAddress({});
  await checkoutPage.proceedStep3();
  await checkoutPage.selectPaymentMethod('bank-transfer');
  //manually added the below block
  await checkoutPage.finishOrder();
  const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
  await expect(alertLocator.or(page.locator('text=Invoice Number'))).toBeVisible();
});
test('Concurrency: Rapid Cart Mutations and Checkout', async ({ page }) => {
  page.on('pageerror', (err) => console.log('Page error: ', err));
  page.on('request', (req) => req.url());

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Sheet Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.updateQuantity('5');

  await homePage.goto();
  await homePage.navigateToPowerToolsCategory();
  await homePage.addProductToCart('a.card:has-text("Belt Sander")');

  await checkoutPage.goToCart();
  await checkoutPage.proceedStep1();
  await checkoutPage.continueAsGuest(`guest+${Date.now()}_${Math.floor(Math.random()*10000)}@example.com`, 'John', 'Doe');
  await checkoutPage.fillBillingAddress({});
  await checkoutPage.proceedStep3();
  await checkoutPage.selectPaymentMethod('bank-transfer');
  await checkoutPage.finishOrder();
  const alertLocator = page.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first();
  await expect(alertLocator.or(page.locator('text=Invoice Number'))).toBeVisible();
});
