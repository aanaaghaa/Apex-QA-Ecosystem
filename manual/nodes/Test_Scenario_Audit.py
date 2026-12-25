import re
from bs4 import BeautifulSoup
from ..state import QAState
from collections import defaultdict

def _collect_valid_selectors(dom_registry: dict[str, str]) -> set[str]:
    """Collects all real [data-test], #id, and tag names present across all audited pages."""
    valid = set()
    for html in dom_registry.values():
        soup = BeautifulSoup(html, "html.parser")
        for el in soup.find_all(True):
            if el.get("data-test"):
                valid.add(el["data-test"])
            if el.get("id"):
                valid.add(f"#{el['id']}")
            valid.add(el.name)
    return valid


def audit_scenarios_node(state: QAState) -> dict:
    """Deterministic auditor verifying scenario coverage, API seeding, and grounded locators."""
    plan = state.get("structured_test_plan") or {}
    scenarios = plan.get("scenarios", [])
    raw_reqs = state.get("raw_requirements", "")
    dom_registry = state.get("dom_registry") or {}

    issues = []

    # 1. Check scenario expansion count (at least 3 per input Scenario:)
    input_scenario_count = max(1, len(re.findall(r"^\s*Scenario:", raw_reqs, re.MULTILINE)))
    by_feature = defaultdict(list)

    for sc in scenarios:
        by_feature[sc.get("feature_name", "Unnamed Feature")].append(sc)

    if len(by_feature) < input_scenario_count:
        issues.append(f"Expected {input_scenario_count} distinct features, got {len(by_feature)}.")

    for feat, feat_scenarios in by_feature.items():
        if len(feat_scenarios) < 3:
            issues.append(f"Feature '{feat}' has only {len(feat_scenarios)} scenarios (expected at least 3).")
        feat_cats = {s.get("category") for s in feat_scenarios}
        for req_cat in ("Positive_E2E", "Negative_Validation", "Boundary_Stress"):
            if req_cat not in feat_cats:
                issues.append(f"Feature '{feat}' is missing required category: {req_cat}.")

    # 3. Verify locators are grounded in real DOM attributes (no DOM_ELEMENT_MISSING or hallucinated data-test)
    valid_selectors = _collect_valid_selectors(dom_registry)
    for sc in scenarios:
        sc_id = sc.get("scenario_id", "UNKNOWN")
        has_api_step = False
        for step in sc.get("steps", []):
            slug = step.get("page_slug", "")
            loc = step.get("target_locator", "")
            if slug == "api_backend":
                has_api_step = True
                continue
            if "DOM_ELEMENT_MISSING" in loc:
                issues.append(f"{sc_id}: Unresolved locator '{loc}' on page '{slug}'.")
            dt_match = re.search(r"data-test=['\"]([^'\"]+)['\"]", loc)
            if dt_match and dt_match.group(1) not in valid_selectors:
                issues.append(f"{sc_id}: Hallucinated data-test='{dt_match.group(1)}' not found in DOM.")

        if sc.get("requires_api_seeding") and not has_api_step:
            issues.append(f"{sc_id}: requires_api_seeding=True but no 'api_backend' step found.")

            # 4. Verify multi-step wizard pages include intermediate progression buttons before final submission
    wizard_map = _extract_wizard_progression_buttons(dom_registry)
    for sc in scenarios:
        sc_id = sc.get("scenario_id", "UNKNOWN")
        steps = sc.get("steps", [])
        pages_in_sc = {s.get("page_slug") for s in steps}

        for slug, req_btns in wizard_map.items():
            if slug not in pages_in_sc:
                continue
            page_locs = " ".join(s.get("target_locator", "") for s in steps if s.get("page_slug") == slug)
            # Only enforce full progression if the scenario advances past step 1 (e.g., guest/login/payment/finish)
            advances_wizard = any(k in page_locs for k in ("guest", "login", "payment", "finish", "proceed-2", "proceed-3"))
            if advances_wizard:
                missing_btns = [f"[data-test='{b}']" for b in req_btns if b not in page_locs]
                if missing_btns:
                    issues.append(
                        f"{sc_id}: Page '{slug}' is a multi-step wizard requiring progression buttons "
                        f"{[f'[data-test=\"{b}\"]' for b in req_btns]} in sequence, but skipped {missing_btns}."
                    )

    passed = len(issues) == 0
    feedback = "All scenarios grounded with valid locators, API steps, and coverage matrix." if passed else "; ".join(issues)

    return {
        "scenario_audit_passed": passed,
        "scenario_audit_feedback": feedback,
    }

def _extract_wizard_progression_buttons(dom_registry: dict[str, str]) -> dict[str, list[str]]:
    """Dynamically detects forward step-progression [data-test] buttons inside multi-step wizard containers."""
    wizard_buttons = {}
    for slug, html in dom_registry.items():
        soup = BeautifulSoup(html, "html.parser")
        steps = soup.select("aw-wizard-step, .tab-pane, [role='tabpanel']")
        if len(steps) > 1:
            btns = []
            # Search inside wizard step containers first so page-level nav buttons (like continue-shopping) are excluded
            search_root = soup.select_one("aw-wizard, .wizard, form") or soup
            for el in search_root.find_all(["button", "a"]):
                dt = el.get("data-test", "")
                text = el.get_text(strip=True).lower()
                if any(ex in dt or ex in text for ex in ("shopping", "back", "cancel", "prev")):
                    continue
                if dt and (dt.startswith("proceed") or any(k in text for k in ("proceed", "next"))):
                    if dt not in btns:
                        btns.append(dt)
            if len(btns) > 1:
                wizard_buttons[slug] = btns
    return wizard_buttons


