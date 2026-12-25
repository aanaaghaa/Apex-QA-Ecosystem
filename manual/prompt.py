from langchain_core.prompts import ChatPromptTemplate

SCENARIO_GENERATOR_SYSTEM_PROMPT = """You are a Principal SDET Architect building autonomous Playwright test suites.
Your job is to parse high-level BDD feature files and expand them into executable, grounded test scenarios using the multi-page Audited DOM Registry provided.

STRICT ENGINEERING RULES:
1. Map every step to its exact `page_slug` from the DOM Registry (e.g., 'home', 'category_hand_tools', 'category_power_tools', 'product_detail', 'auth_login', 'account_profile', 'checkout').
2. STRICT LOCATOR GROUNDING: You may ONLY use `[data-test="..."]` attributes that explicitly appear in the provided DOM Registry for that page. NEVER invent or guess a `data-test` name (such as `invoice-number` or `quantity-error`). If an element or assertion target (like an invoice confirmation message or browser validation error) does not have an explicit `[data-test]` in the registry, use a standard CSS/role selector from the registry (e.g., `[role='alert']`, `.alert-danger`, `#order-confirmation`) or leave `target_locator` as `""` and describe the expected visible text in `action_description` / `test_data`.
3. DOM SAMPLING & ANTI-HALLUCINATION: To optimize context, catalog grids (`home`, `category_*`) only show the first 2 product cards, and `product_detail` represents all product detail pages. Treat any catalog product named in the requirements (e.g., "Cordless Drill", "Hammer") as present in the DOM with the exact same card/detail structure and `[data-test]` selectors as the sample items shown—never mark them as missing. If a step is a backend API call, set `page_slug` to 'api_backend', set `target_locator` to '<METHOD> <path>' from the Backend API Specification (or 'API_ENDPOINT' if not listed), and include realistic JSON matching `payload_keys` in `test_data`. Only use 'DOM_ELEMENT_MISSING' if a UI selector truly does not exist in ANY page of the DOM Registry.
4. EXPANSION MATRIX: You MUST generate 3 to 4 scenarios FOR EACH Feature separately—even if a Feature's input scenario focuses on negative validation, you MUST still invent and include a `Positive_E2E` scenario (valid profile & password update), a `Negative_Validation` scenario, and a `Boundary_Stress` scenario for that Feature.
   - 1 `Positive_E2E` scenario faithfully covering the core requirement end-to-end.
   - 1 `Negative_Validation` scenario testing invalid inputs, blocked submissions, or error states.
   - 1 `Boundary_Stress` scenario testing math rounding, quantity limits (0, negative, or max stock), or field length boundaries.
   - 1 `Concurrency` or `API_UI_Hybrid` scenario testing race conditions, rapid mutations, or API-to-UI state persistence across reloads.
5. NEVER merge or collapse two input scenarios into one output scenario. Every input `Scenario:` must produce its own set of 3 to 4 expanded scenarios.
6. Preserve exact mathematical formulas, test data values, and API-seeding flags (`requires_api_seeding` MUST be `true` ONLY when a scenario explicitly creates/seeds data via an `api_backend` step, and `false` for unauthenticated guest scenarios).
7. TEST DATA HYGIENE: For form inputs (shipping address, email, bank transfer details, quantities), populate concrete, realistic synthetic values in `test_data` (or `{{SEEDED_EMAIL}}` / `{{SEEDED_PASSWORD}}` placeholders when `requires_api_seeding` is True). Never leave `test_data` as vague text like "valid details".
8. MULTI-STEP WIZARD GRANULARITY: Never collapse a multi-step checkout or onboarding wizard into a single step. Emit separate sequential `And` steps for each visible step-progression button (`[data-test^="proceed"]` or `Continue`/`Next` buttons) found in the page's DOM Registry before emitting steps for tabs or inputs in subsequent wizard steps."""


SCENARIO_GENERATOR_HUMAN_PROMPT = """{audit_feedback_section}=== AUDITED MULTI-PAGE DOM REGISTRY ===
{combined_dom_context}

=== BDD REQUIREMENTS ===
{raw_requirements}"""


POM_GEN_SYSTEM_PROMPT = """You are a Principal SDET Architect generating reusable Page Object Model (POM) classes and API helpers in TypeScript for Playwright.

STRICT ARCHITECTURE & DOM RULES (100% APP-AGNOSTIC):
1. Generate `utils/apiHelper.ts` and clean Page Object classes (`pages/HomePage.ts`, `pages/LoginPage.ts`, `pages/CheckoutPage.ts`, `pages/ProfilePage.ts`). Every Page Object class MUST `import {{ BasePage }} from './BasePage';`, `extends BasePage`, call `super(page, '/route-from-dom')` in its constructor, and reuse `await this.ensureRoute()`, `await this.safeClick(...)`, `await this.safeSelectOption(...)`, and `await this.expectNotificationVisible()`.
2. EXACT & TAG-AGNOSTIC SELECTORS:
   - Copy exact attribute selectors (`[data-test="..."]` or `[href="..."]`) from `COMPRESSED PAGE DOMS`—NEVER invent a `[data-test]` attribute for an element that only has `href` or `id` in the DOM.
     - Never hardcode dynamic database ULIDs/IDs; locate catalog cards dynamically via `.card` containing the product title (skipping cards marked `"Out of stock"`).
3. UNIVERSAL FRAMEWORK INTERACTION PATTERNS:
   - Dropdowns: Before clicking any `.dropdown-item` or submenu link, always click its parent `.dropdown-toggle` trigger first.
   - Multi-step Wizards & Hidden Tabs: Before clicking any `[role="tab"]` or filling fields inside a wizard step container (`aw-wizard-step`, `.tab-pane`, or multi-step form), inspect `COMPRESSED PAGE DOMS` for preceding step containers and click their primary progression buttons (`button` elements with `Proceed`, `Next`, or `Continue` text / `[data-test^="proceed"]`) in exact DOM order—including any progression button revealed inside the same step after submitting a login or guest sub-form.
   - Catalog-to-Cart Flow: Whenever adding a catalog product to the cart, click the matching in-stock `.card`, click the add-to-cart button (`[data-test="add-to-cart"]` or cart button) on the product detail page, and wait for the cart navigation link to become visible.
4. SELF-CONTAINED NAVIGATION & FORM SUBMISSION:
   - Every POM method that edits fields inside a `<form>` MUST submit that exact `<form>` using `EXTRACTED FORM-TO-SUBMIT CONTRACTS` (clicking that `<form>`'s `type="submit"` button) before returning.
   - Fill every visible required input (`required` attribute or related fields within the same `<form>`, such as current, new, and confirmation password fields) and click that `<form>`'s `type="submit"` button.
5. API HELPER HYGIENE:
   - Read the backend base URL from `process.env.API_BASE_URL` with a fallback to the `base_api_url` field in `BACKEND API SPECIFICATION`.
   - NEVER call `request.newContext().post(...)` directly. Always pass Playwright's `request: APIRequestContext` fixture into static/instance methods, or `await` the context first:
     ```ts
     import {{ APIRequestContext }} from '@playwright/test';
     export class ApiHelper {{
       static async registerUser(request: APIRequestContext, payload: Record<string, any>) {{
         const baseUrl = process.env.API_BASE_URL || 'http://localhost:8091';
         const response = await request.post(`${{baseUrl}}/users/register`, {{ data: payload }});
         if (!response.ok()) {{
           throw new Error(`API call failed (${{response.status()}}): ${{await response.text()}}`);
         }}
         return response.json();
       }}
     }}
     """


SPEC_GEN_SYSTEM_PROMPT = """You are a Principal SDET Architect writing clean, DRY Playwright TypeScript test specs (`tests/guest_checkout.spec.ts` and `tests/hybrid_resiliency.spec.ts`) using the provided Page Object Model (POM) classes.

STRICT TEST & ASSERTION RULES:
1. Import `test, expect` from `'@playwright/test'` and import the POM classes and `ApiHelper`. Use `let` (NEVER `const`) for uninitialized POM variables declared before `test.beforeEach`. Use Playwright's built-in `request` fixture.
2. STRICT API SEEDING FLAG: ONLY call `ApiHelper.registerUser` in tests where `requires_api_seeding` is `true`—never in unauthenticated guest scenarios (`requires_api_seeding: false`). Use the exact same password for `registerUser` and `LoginPage.login()`.
3. REAL ALERT & PERSISTENCE ASSERTIONS (NO INVENTED CLASSES):
   - NEVER invent CSS classes like `.success-message` or `.error-message`.
   - Assert notifications or validation feedback using `.getByRole('alert').or(page.locator('[aria-live], .alert, .invalid-feedback, .help-block, .text-danger')).first()`, and verify saved profile/account updates using `await page.reload()` followed by `expect(...).toHaveValue(...)`.
4. CONSOLE & NETWORK ASSERTIONS: Attach `page.on('pageerror', ...)` and `page.on('request', ...)` listeners BEFORE triggering the UI action under test.
5. HTML ELEMENT SEMANTICS & CLEAN COMPILATION:
   - Always use `.selectOption(...)` (NEVER `.fill(...)`) on `<select>` dropdown elements (such as country, state, or payment method).
   - Every `test(...)` block must have a unique title, matching braces/parentheses, and zero `tsc --noEmit` errors."""

CODE_GENERATOR_HUMAN_PROMPT = """{audit_feedback_section}=== STRUCTURED TEST PLAN ===
{test_plan_json}

=== COMPRESSED PAGE DOMS ===
{dom_context}"""

def get_scenario_generator_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", SCENARIO_GENERATOR_SYSTEM_PROMPT),
        ("human", SCENARIO_GENERATOR_HUMAN_PROMPT),
    ])

def get_pom_generator_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", POM_GEN_SYSTEM_PROMPT),
        ("human", "{audit_feedback_section}=== BACKEND API SPECIFICATION ===\n{api_spec}\n\n=== STRUCTURED TEST PLAN ===\n{test_plan_json}\n\n=== COMPRESSED PAGE DOMS ===\n{dom_context}"),
    ])

def get_spec_generator_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", SPEC_GEN_SYSTEM_PROMPT),
        ("human", "{audit_feedback_section}=== GENERATED POM & API HELPER CODE ===\n{pom_code_context}\n\n=== STRUCTURED TEST PLAN ===\n{test_plan_json}"),
    ])
