import os
import json
from typing import Dict
from pydantic import BaseModel, Field
from langchain_community.callbacks import get_openai_callback
from ..state import QAState
from ..prompt import get_pom_generator_prompt, get_spec_generator_prompt
from ..config import get_llm
from bs4 import BeautifulSoup
import re

def _format_ts_code(code: str, is_spec: bool = False) -> str:
    # If the LLM returned single-line minified TS, expand statements onto clean lines
    if code.count("\n") < 5:
        code = re.sub(r';\s*', ';\n', code)
        code = re.sub(r'\{\s*', ' {\n  ', code)
        code = re.sub(r'\}\s*', '\n}\n', code)

     # 2. Deterministically make static test emails unique per test run (prevents 409 Conflict on any app)
    if is_spec:
        code = re.sub(
            r"(['\"])([a-zA-Z0-9._%+-]+)@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\1",
            r"`\2+${Date.now()}_${Math.floor(Math.random()*10000)}@\3`",
            code,
        )
    return code.strip() + "\n"

def _extract_form_contracts(dom_registry: Dict[str, str], relevant_slugs: set) -> str:
    contracts = {}
    for slug, html in dom_registry.items():
        if slug not in relevant_slugs:
            continue
        soup = BeautifulSoup(html, "html.parser")
        page_forms = []
        for idx, form in enumerate(soup.find_all("form"), 1):
            inputs = [
                el.get("data-test") or el.get("name") or el.get("id")
                for el in form.find_all(["input", "select", "textarea"])
                if el.get("type") not in ("hidden", "submit")
            ]
            submits = [
                btn.get("data-test") or btn.get("id") or btn.get_text(strip=True)
                for btn in form.find_all(["button", "input"])
                if btn.get("type") == "submit" or btn.name == "button"
            ]
            if inputs:
                page_forms.append({"form_index": idx, "fields": [i for i in inputs if i], "submit_triggers": [s for s in submits if s]})
        if page_forms:
            contracts[slug] = page_forms
    return json.dumps(contracts, indent=2) if contracts else "None"

AUTOMATION_DIR = "automation"

class PomFoundationBundle(BaseModel):
    api_helper_ts: str = Field(description="Complete TypeScript code for automation/utils/apiHelper.ts")
    home_page_ts: str = Field(description="Complete TypeScript POM class for automation/pages/HomePage.ts")
    login_page_ts: str = Field(description="Complete TypeScript POM class for automation/pages/LoginPage.ts")
    checkout_page_ts: str = Field(description="Complete TypeScript POM class for automation/pages/CheckoutPage.ts")
    profile_page_ts: str = Field(description="Complete TypeScript POM class for automation/pages/ProfilePage.ts")

class SingleSpecFile(BaseModel):
    spec_ts: str = Field(description="Complete, concise Playwright TypeScript spec file code.")

class SingleFilePatch(BaseModel):
    patched_ts: str = Field(description="Complete, corrected TypeScript file code for the single failing file.")

def _scaffold_playwright_workspace():
    os.makedirs(os.path.join(AUTOMATION_DIR, "pages"), exist_ok=True)
    os.makedirs(os.path.join(AUTOMATION_DIR, "tests"), exist_ok=True)
    os.makedirs(os.path.join(AUTOMATION_DIR, "utils"), exist_ok=True)

    pkg_path = os.path.join(AUTOMATION_DIR, "package.json")
    if not os.path.exists(pkg_path) or os.path.getsize(pkg_path) == 0:
        pkg = {
            "name": "toolshop-playwright-ts",
            "version": "1.0.0",
            "scripts": {"test": "playwright test"},
            "devDependencies": {
                "@playwright/test": "^1.48.0",
                "@types/node": "^20.11.0",
                "typescript": "^5.4.0"
            }
        }
        with open(pkg_path, "w", encoding="utf-8") as f:
            json.dump(pkg, f, indent=2)

    tsconfig_path = os.path.join(AUTOMATION_DIR, "tsconfig.json")
    if not os.path.exists(tsconfig_path) or os.path.getsize(tsconfig_path) == 0:
        tsconfig = {
            "compilerOptions": {
                "target": "ES2022",
                "module": "commonjs",
                "strict": True,
                "noImplicitAny": False,
                "esModuleInterop": True,
                "skipLibCheck": True,
                "types": ["node", "@playwright/test"]
            },
            "include": ["pages/**/*.ts", "tests/**/*.ts", "utils/**/*.ts"]
        }
        with open(tsconfig_path, "w", encoding="utf-8") as f:
            json.dump(tsconfig, f, indent=2)

    pw_config_path = os.path.join(AUTOMATION_DIR, "playwright.config.ts")
    if not os.path.exists(pw_config_path) or os.path.getsize(pw_config_path) == 0:
        pw_config = """import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  timeout: 15000,
  outputDir: 'C:/temp/pw-results',
  fullyParallel: false,
  workers: 1,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
    ['json', { outputFile: 'test-results/results.json' }]
  ],
  use: {
    baseURL: process.env.APP_BASE_URL || 'http://localhost:4200',
    headless: true,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure'
  }
});
"""
        with open(pw_config_path, "w", encoding="utf-8") as f:
            f.write(pw_config)

    base_page_path = os.path.join(AUTOMATION_DIR, "pages", "BasePage.ts")
    if not os.path.exists(base_page_path) or os.path.getsize(base_page_path) == 0:
        base_page_ts = """import { Page, Locator, expect } from '@playwright/test';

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
"""
        with open(base_page_path, "w", encoding="utf-8") as f:
            f.write(base_page_ts)


        with open(base_page_path, "w", encoding="utf-8") as f:
            f.write(base_page_ts)


def generate_automation_code_node(state: QAState) -> dict:
    _scaffold_playwright_workspace()

    test_plan = state.get("structured_test_plan")
    if not test_plan:
        with open("generated_scenarios/structured_test_plan.json", "r", encoding="utf-8") as f:
            test_plan = json.load(f)

    api_spec = ""
    if os.path.exists("requirements/api_endpoints.json"):
        with open("requirements/api_endpoints.json", "r", encoding="utf-8") as f:
            api_spec = f.read()

    dom_registry: Dict[str, str] = state.get("dom_registry") or {}
    relevant_slugs = {
        slug
        for sc in test_plan.get("scenarios", [])
        for slug in sc.get("pages_involved", [])
    }
    dom_context = "\n".join(
        f"=== PAGE: {slug} ===\n{html}"
        for slug, html in dom_registry.items()
        if slug in relevant_slugs
    )
    form_contracts = _extract_form_contracts(dom_registry, relevant_slugs)
    dom_context += f"\n\n=== EXTRACTED FORM-TO-SUBMIT CONTRACTS ===\n{form_contracts}"
    live_trace = state.get("live_trace", "")
    if live_trace:
        dom_context += f"\n\n=== VERIFIED LIVE BROWSER EXECUTION TRACE (USE THESE EXACT RUNTIME STEPS & OPTIONS) ===\n{live_trace}"

    feedback = state.get("code_audit_feedback", "")
    existing_files = state.get("automation_files") or {}
    existing_code_dump = ""
    if feedback and existing_files:
        existing_code_dump = "\n\n=== CURRENT FILES TO PATCH ===\n" + "\n".join(
            f"--- {path} ---\n{code}" for path, code in existing_files.items()
        )
    feedback_section = (
        f"=== FIX THESE ERRORS FROM PREVIOUS RUN ===\n{feedback}{existing_code_dump}\n\n"
        if feedback else ""
    )
    failing_files = []
    if feedback and existing_files:
        for rel_path in existing_files:
            win_path = rel_path.replace("/", "\\")
            if rel_path in feedback or win_path in feedback:
                failing_files.append(rel_path)
        

    llm = get_llm()
    pom_chain = get_pom_generator_prompt() | llm.with_structured_output(PomFoundationBundle)
    spec_chain = get_spec_generator_prompt() | llm.with_structured_output(SingleSpecFile)
    patch_chain = get_pom_generator_prompt() | llm.with_structured_output(SingleFilePatch)

    with get_openai_callback() as cb:
        if failing_files:
            written_files = dict(existing_files)
            for target_file in failing_files:
                print(f"  [Self-Heal] Surgical patch targeting ONLY: {target_file}")
                patch_prompt_feedback = (
                    f"=== SURGICAL SINGLE-FILE PATCH: FIX ONLY '{target_file}' ===\n"
                    f"{feedback}\n\n"
                    f"--- CURRENT '{target_file}' TO FIX ---\n{written_files[target_file]}\n\n"
                    f"--- OTHER GENERATED FILES (DO NOT CHANGE THEIR METHOD SIGNATURES) ---\n"
                    + "\n".join(f"--- {p} ---\n{c}" for p, c in written_files.items() if p != target_file)
                )
                patch_res: SingleFilePatch = patch_chain.invoke({
                    "audit_feedback_section": patch_prompt_feedback,
                    "api_spec": api_spec,
                    "test_plan_json": json.dumps(test_plan, indent=2),
                    "dom_context": dom_context,
                })
                written_files[target_file] = patch_res.patched_ts
            print(f"  [CodeGen Surgical Patch] Patched {len(failing_files)} file(s) | Tokens: {cb.total_tokens:,} | Cost: ${cb.total_cost:.5f}")
        else:

            # Phase 1: Generate POMs + API Helper
            pom_bundle: PomFoundationBundle = pom_chain.invoke({
                "audit_feedback_section": feedback_section,
                "api_spec": api_spec,
                "test_plan_json": json.dumps(test_plan, indent=2),
                "dom_context": dom_context,
            })

            pom_files = {
                "utils/apiHelper.ts": pom_bundle.api_helper_ts,
                "pages/HomePage.ts": pom_bundle.home_page_ts,
                "pages/LoginPage.ts": pom_bundle.login_page_ts,
                "pages/CheckoutPage.ts": pom_bundle.checkout_page_ts,
                "pages/ProfilePage.ts": pom_bundle.profile_page_ts,
            }
            pom_code_context = "\n".join(f"--- {p} ---\n{code}" for p, code in pom_files.items())

                    # Phase 2A: Generate guest_checkout.spec.ts (Feature 1 scenarios only)
            guest_plan = {
                "scenarios": [s for s in test_plan.get("scenarios", []) if "checkout" in s.get("pages_involved", [])]
            }
            guest_spec: SingleSpecFile = spec_chain.invoke({
                "audit_feedback_section": feedback_section,
                "pom_code_context": pom_code_context,
                "test_plan_json": json.dumps(guest_plan, indent=2),
            })

            # Phase 2B: Generate hybrid_resiliency.spec.ts (Feature 2 scenarios only)
            hybrid_plan = {
                "scenarios": [s for s in test_plan.get("scenarios", []) if "checkout" not in s.get("pages_involved", [])]
            }
            hybrid_spec: SingleSpecFile = spec_chain.invoke({
                "audit_feedback_section": feedback_section,
                "pom_code_context": pom_code_context,
                "test_plan_json": json.dumps(hybrid_plan, indent=2),
            })

            print(f"  [CodeGen 2-Phase] Tokens: {cb.total_tokens:,} (In: {cb.prompt_tokens:,}, Out: {cb.completion_tokens:,}) | Cost: ${cb.total_cost:.5f}")

            written_files = {
            **pom_files,
            "tests/guest_checkout.spec.ts": guest_spec.spec_ts,
            "tests/hybrid_resiliency.spec.ts": hybrid_spec.spec_ts,
        }

        for rel_path, content in written_files.items():
            full_path = os.path.join(AUTOMATION_DIR, rel_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(_format_ts_code(content, is_spec=rel_path.endswith(".spec.ts")))
            print(f"  Generated: {full_path}")

    return {
        "automation_files": written_files,
        "retry_count": state.get("retry_count", 0) + 1
    }
