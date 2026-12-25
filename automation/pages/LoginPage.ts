import { BasePage } from './BasePage';

export class LoginPage extends BasePage {
  constructor(page: any) {
    super(page, '/auth/login');
  }

  async login(email: string, password: string) {
    await this.ensureRoute();
    await this.page.fill('[data-test="email"]', email);
    await this.page.fill('[data-test="password"]', password);
    await this.safeClick('[data-test="login-submit"]');
  }
}
