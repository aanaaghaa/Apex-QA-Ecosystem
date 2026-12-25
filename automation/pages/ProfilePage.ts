import { BasePage } from './BasePage';
import { expect } from '@playwright/test';

export class ProfilePage extends BasePage {
  constructor(page: any) {
    super(page, '/account/profile');
  }

  async navigateToProfile() {
    await this.safeClick('[data-test="nav-menu"]');
    await this.safeClick('[data-test="nav-my-profile"]');
    await this.ensureRoute();
  }

  async updatePhone(phone: string) {
    //2 lines below are manually added
    const phoneInput = this.page.locator('[data-test="phone"]');
  await expect(phoneInput).not.toHaveValue('', { timeout: 5000 }).catch(() => {});
    await this.page.fill('[data-test="phone"]', phone);
    await this.safeClick('[data-test="update-profile-submit"]');
  }

  async changePassword(currentPass: string, newPass: string, confirmPass: string) {
    await this.page.fill('[data-test="current-password"]', currentPass);
    await this.page.fill('[data-test="new-password"]', newPass);
    await this.page.fill('[data-test="new-password-confirm"]', confirmPass);
    await this.safeClick('[data-test="change-password-submit"]');
  }
}
