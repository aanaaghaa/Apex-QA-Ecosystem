import { BasePage } from './BasePage';

export class HomePage extends BasePage {
  constructor(page: any) {
    super(page, '/');
  }

  async navigateToPowerToolsCategory() {
    await this.safeClick('[data-test="nav-categories"]');
    await this.safeClick('[data-test="nav-power-tools"]');
  }

  async addProductToCart(productSelector: string) {
    await this.safeClick(productSelector);
    await this.safeClick('[data-test="add-to-cart"]');
    await this.page.waitForSelector('[data-test="nav-cart"]');
  }
}
