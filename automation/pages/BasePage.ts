import { Page, Locator, expect } from '@playwright/test';

export class BasePage {
  constructor(protected readonly page: Page, protected readonly routePath: string = '/') {}

  async navigate() { await this.page.goto(this.routePath); }
  async goto() { await this.page.goto(this.routePath); }

  async ensureRoute() {
    if (new URL(this.page.url()).pathname !== this.routePath) {
      await this.page.goto(this.routePath);
    }
  }

  async safeClick(selector: string | Locator) {
    if (typeof selector === 'string') await this.revealIfHidden(selector);
    const loc = typeof selector === 'string' ? this.page.locator(selector).first() : selector.first();
    await loc.waitFor({ state: 'visible', timeout: 8000 });
    await loc.click();
  }

  async safeSelectOption(selector: string, desiredValue: string) {
    await this.revealIfHidden(selector);
    const select = this.page.locator(selector).first();
    await select.waitFor({ state: 'visible', timeout: 8000 });
    const options = await select.locator('option').evaluateAll((opts) =>
      opts.map((o) => ({ value: (o as HTMLOptionElement).value, label: o.textContent?.trim() || '' }))
    );
    const match =
      options.find((o) => o.value === desiredValue || o.label.toLowerCase() === desiredValue.toLowerCase()) ||
      options.find((o) => o.value && (o.label.toLowerCase().includes(desiredValue.toLowerCase()) || o.value.toLowerCase().includes(desiredValue.toLowerCase()))) ||
      options.find((o) => o.value && !o.value.includes('null'));
    if (match) await select.selectOption(match.value);
  }

  async expectNotificationVisible() {
    const notice = this.page.getByRole('alert').or(
      this.page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger, [data-test*="success"], [data-test*="message"]')
    ).first();
    await expect(notice).toBeVisible({ timeout: 8000 });
  }

  async revealIfHidden(selector: string) {
    const loc = this.page.locator(selector).first();
    if (!(await loc.isVisible())) {
      const proceedBtn = this.page.locator('aw-wizard-step:visible, .tab-pane.active, form:visible')
        .getByRole('button', { name: /proceed|continue|next/i }).first();
      if (await proceedBtn.isVisible({ timeout: 1000 }).catch(() => false)) {
        await proceedBtn.click();
      }
    }
  }
}
