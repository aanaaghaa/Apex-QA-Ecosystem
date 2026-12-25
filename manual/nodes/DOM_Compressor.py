from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from ..state import QAState
from bs4 import BeautifulSoup, Comment
from ..config import ALLOWED_ATTRS, NOISY_TAGS, MAX_REPEATED_CARDS, CARD_SELECTORS
import os
from dotenv import load_dotenv

load_dotenv()
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:4200").rstrip("/")

def _seed_page_state(page, target_url: str, pre_actions: list[str])  -> list[str]:
    """Handles route prerequisites and optional UI triggers cleanly."""
    warnings = []

    if "/checkout" in target_url:
        page.goto(f"{APP_BASE_URL}/", wait_until="networkidle")
        page.locator('[data-test^="product-"]').first.click()
        page.locator('[data-test="add-to-cart"]').wait_for(state="visible", timeout=10000)
        page.locator('[data-test="add-to-cart"]').click()
        page.locator('[data-test="nav-cart"]').wait_for(state="visible", timeout=10000)

    elif "/account" in target_url:
        page.goto(f"{APP_BASE_URL}/auth/login", wait_until="networkidle")
        page.locator('[data-test="email"]').fill("customer@practicesoftwaretesting.com")
        page.locator('[data-test="password"]').fill("welcome01")
        page.locator('[data-test="login-submit"]').click()
        page.wait_for_url("**/account**", timeout=10000)

    elif "/product/detail" in target_url:
        page.goto(f"{APP_BASE_URL}/", wait_until="networkidle")
        page.locator('[data-test^="product-"]').first.click()
        page.locator('[data-test="product-name"]').wait_for(state="visible", timeout=10000)

    else:
        page.goto(target_url, wait_until="networkidle")

    page.goto(target_url, wait_until="networkidle")
    # Wait for Angular root to render content 
    page.locator("app-root router-outlet ~ *").first.wait_for(state="attached", timeout=10000)

    # Only trigger validation or cart clicks if explicitly requested in state
    if "trigger_validation" in pre_actions:
        submit_btn = page.locator('form button[type="submit"], form input[type="submit"]').first
        if submit_btn.count() > 0 and submit_btn.is_visible() and submit_btn.is_enabled():
            try:
                submit_btn.click(timeout=2000)
                page.locator('.invalid-feedback, .alert-danger, [role="alert"]').first.wait_for(
                    state="visible", timeout=2000
                )
            except PlaywrightTimeoutError:
                warnings.append("Validation trigger clicked, but no error banner appeared.")

    if "trigger_add_to_cart" in pre_actions:
        add_btn = page.locator('[data-test="add-to-cart"]').first
        if add_btn.count() > 0 and add_btn.is_visible() and add_btn.is_enabled():
            try:
                add_btn.click(timeout=2000)
                page.locator('[data-test="nav-cart"], .toast-message, [role="alert"]').first.wait_for(
                    state="visible", timeout=5000
                )
            except PlaywrightTimeoutError:
                warnings.append("Add-to-cart clicked, but no cart badge/toast appeared.")

    return warnings


def fetch_html_node(state: QAState) -> dict:
    """Captures live Angular DOM + paired backend API traffic."""
    target_url = state["target_url"]
    pre_actions = state.get("pre_actions", [])
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
    warnings = _seed_page_state(page, target_url, pre_actions)
    raw_html = page.content()
    browser.close()

    return {
        "raw_html": raw_html,
        
        "warnings": warnings
    }

def compress_dom_node(state: QAState) -> dict:
    raw_html = state["raw_html"]
    soup = BeautifulSoup(raw_html, "html.parser")

    for tag in soup(NOISY_TAGS):
        tag.decompose()

    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    product_cards = soup.select(CARD_SELECTORS)
    if len(product_cards) > MAX_REPEATED_CARDS:
        for extra_card in product_cards[MAX_REPEATED_CARDS:]:
            extra_card.decompose()

    retry_count = state.get("retry_count", 0)
    for tag in soup.find_all(True):
        cleaned_attrs = {}
        for attr, val in tag.attrs.items():
            if attr in ALLOWED_ATTRS or attr.startswith("data-test"):
                if attr == "class" and isinstance(val, list) and retry_count == 0:
                    semantic = [c for c in val if any(k in c.lower() for k in ("alert", "error", "invalid", "feedback", "danger"))]
                    cleaned_attrs[attr] = " ".join(list(dict.fromkeys(val[:3] + semantic)))
                else:
                    cleaned_attrs[attr] = " ".join(val) if isinstance(val, list) else val
        tag.attrs = cleaned_attrs

    # Iterate in reverse so nested empty divs/spans unwrap cleanly
    if retry_count == 0:
        for tag in reversed(soup.find_all(["div", "span"])):
            has_direct_text = any(isinstance(child, str) and child.strip() for child in tag.contents)
            if not tag.attrs and not has_direct_text:
                tag.unwrap()

        compressed = " ".join(str(soup.body or soup).split())

        # Observability metrics for demo/reporting
        raw_len = len(raw_html)
        comp_len = len(compressed)
        reduction_pct = round(((raw_len - comp_len) / raw_len) * 100, 2) if raw_len else 0.0

        return {
            "compressed_dom": compressed,
            "retry_count": state.get("retry_count", 0),
            "compression_metrics": {
                "raw_chars": raw_len,
                "compressed_chars": comp_len,
                "reduction_pct": reduction_pct
            }
    }
