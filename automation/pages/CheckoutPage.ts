import { BasePage } from './BasePage';

export class CheckoutPage extends BasePage {
  constructor(page: any) {
    super(page, '/checkout');
  }

  async goToCart() {
    await this.safeClick('[data-test="nav-cart"]');
    await this.ensureRoute();
  }

  async updateQuantity(quantity: string) {
    await this.page.fill('[data-test="product-quantity"]', quantity);
    await this.page.press('[data-test="product-quantity"]', 'Enter');
  }

  async proceedStep1() {
    await this.safeClick('[data-test="proceed-1"]');
  }

  async continueAsGuest(email: string, firstName: string, lastName: string) {
    //manually added line
    await this.safeClick('a[href="#guest-tab"]'); 
    await this.page.fill('[data-test="guest-email"]', email);
    await this.page.fill('[data-test="guest-first-name"]', firstName);
    await this.page.fill('[data-test="guest-last-name"]', lastName);
    await this.safeClick('[data-test="guest-submit"]');
    //manually added block
    const proceed2 = this.page.locator('[data-test="proceed-2-guest"]').first();
    if (await proceed2.isVisible({ timeout: 2000 }).catch(() => false)) {
      await proceed2.click();
    }
  }

  async fillBillingAddress(addressData: Record<string, string>) {
    await this.safeSelectOption('[data-test="country"]', addressData['country'] || 'US');
    await this.page.fill('[data-test="postal_code"]', addressData['postal_code'] || '12345');
    await this.page.fill('[data-test="house_number"]', addressData['house_number'] || '42');
    await this.page.fill('[data-test="street"]', addressData['street'] || '123 Main St');
    await this.page.fill('[data-test="city"]', addressData['city'] || 'Anytown');
    await this.page.fill('[data-test="state"]', addressData['state'] || 'CA');
  }

  async proceedStep3() {
    await this.safeClick('[data-test="proceed-3"]');
  }

  async selectPaymentMethod(method: string) {
    await this.safeSelectOption('[data-test="payment-method"]', method);
    //manually added block
    const paymentInputs = this.page.locator('form:has([data-test="payment-method"]) input:visible');
  const count = await paymentInputs.count();
  for (let i = 0; i < count; i++) {
    const inp = paymentInputs.nth(i);
    const name = (await inp.getAttribute('data-test')) || '';
    if ((await inp.inputValue()) === '') {
      await inp.fill(name.includes('number') ? '1234567890' : 'Test Bank');
    }
  }
  }

  async finishOrder() {
    await this.safeClick('[data-test="finish"]');
  }
}
