import os
import re
import glob
import json
from typing import List, Literal, Dict
from pydantic import BaseModel, Field
from ..prompt import get_scenario_generator_prompt
from ..state import QAState
from bs4 import BeautifulSoup
from langchain_community.callbacks import get_openai_callback
from ..config import get_llm

SKIP_SLUGS = {"privacy", "contact", "auth_register"}

class TestStep(BaseModel):
    step_type: Literal["Given", "When", "Then", "And"]
    page_slug: str = Field(
        description="The page slug where this action occurs (e.g., 'home', 'auth_login', 'product_detail', 'checkout', 'api_backend', 'category_power_tools', 'account_profile')."
    )
    action_description: str = Field(description="Clear, atomic UI or API action/assertion.")
    target_locator: str = Field(
        description="Exact [data-test='...'], #id, or CSS selector from that page, or '<METHOD> <path>' for api_backend."
    )
    test_data: str = Field(
        default="",
        description="Concrete synthetic input value, JSON API payload, or exact expected assertion/math expression."
    )

class ExpandedScenario(BaseModel):
    scenario_id: str = Field(description="Unique ID like TC_001")
    title: str
    feature_name: str = Field(description="Exact Feature title this scenario belongs to.")
    category: Literal["Positive_E2E", "Negative_Validation", "Boundary_Stress", "API_UI_Hybrid", "Concurrency"]
    pages_involved: List[str] = Field(description="Ordered list of page slugs traversed.")
    requires_api_seeding: bool = Field(description="True if backend API setup is needed before UI execution.")
    steps: List[TestStep]

class TestSuitePlan(BaseModel):
    scenarios: List[ExpandedScenario]

def _extract_compact_locators(html: str) -> str:
    """Strips layout HTML and extracts only interactive elements + selectors (~80% token reduction)."""
    soup = BeautifulSoup(html, "html.parser")
    lines = []
    seen = set()

    for el in soup.find_all(["input", "button", "select", "textarea", "a", "form"]) + soup.select("[data-test], [role='alert']"):
        dt = el.get("data-test")
        el_id = el.get("id")
        name = el.get("name")
        el_type = el.get("type")
        href = el.get("href")
        text = " ".join(el.stripped_strings)[:40]

        selector = f"[data-test='{dt}']" if dt else (f"#{el_id}" if el_id else (f"{el.name}[name='{name}']" if name else el.name))
        meta = [f"tag={el.name}"]
        if el_type:
            meta.append(f"type={el_type}")
        if href:
            meta.append(f"href={href}")
        if text:
            meta.append(f"text='{text}'")

        entry = f"  - {selector} ({', '.join(meta)})"
        if entry not in seen:
            seen.add(entry)
            lines.append(entry)

    return "\n".join(lines)

def load_dom_registry_from_disk(folder: str = "compressed_html") -> Dict[str, str]:
    registry = {}
    for filepath in sorted(glob.glob(os.path.join(folder, "page_*.html"))):
        filename = os.path.basename(filepath)
        slug = filename.replace("page_", "").replace(".html", "")
        if slug in SKIP_SLUGS:
            continue
        with open(filepath, "r", encoding="utf-8") as f:
            registry[slug] = f.read()
    return registry

def _inject_missing_wizard_steps(scenarios: List[ExpandedScenario], dom_registry: Dict[str, str]) -> None:
    """Deterministically inserts skipped wizard progression buttons in exact HTML document order."""
    wizard_map: Dict[str, List[str]] = {}

    for slug, html in dom_registry.items():
        soup = BeautifulSoup(html, "html.parser")
        if len(soup.select("aw-wizard-step, .tab-pane, [role='tabpanel']")) <= 1:
            continue
        search_root = soup.select_one("aw-wizard, .wizard, form") or soup
        btns = []
        for el in search_root.find_all(["button", "a"]):
            dt = el.get("data-test", "")
            text = el.get_text(strip=True).lower()
            if any(ex in dt or ex in text for ex in ("shopping", "back", "cancel", "prev")):
                continue
            if dt and (dt.startswith("proceed") or any(k in text for k in ("proceed", "next"))):
                if dt not in btns:
                    btns.append(dt)
        if len(btns) > 1:
            wizard_map[slug] = btns

    for sc in scenarios:
        for slug, req_btns in wizard_map.items():
            html = dom_registry.get(slug, "")
            soup = BeautifulSoup(html, "html.parser")
            all_els = soup.find_all(True)
            pos_by_dt = {el.get("data-test"): idx for idx, el in enumerate(all_els) if el.get("data-test")}
            page_locs = " ".join(s.target_locator for s in sc.steps if s.page_slug == slug)

            if not any(k in page_locs for k in ("guest", "login", "payment", "finish", "proceed-2", "proceed-3")):
                continue

            for btn_dt in req_btns:
                if btn_dt in page_locs:
                    continue
                btn_pos = pos_by_dt.get(btn_dt, -1)
                insert_idx = None
                for i, s in enumerate(sc.steps):
                    if s.page_slug != slug:
                        continue
                    dt_match = re.search(r"data-test=['\"]([^'\"]+)['\"]", s.target_locator)
                    if dt_match and pos_by_dt.get(dt_match.group(1), -1) > btn_pos:
                        insert_idx = i
                        break

                if insert_idx is None:
                    last_page_idx = max((i for i, s in enumerate(sc.steps) if s.page_slug == slug), default=None)
                    if last_page_idx is not None:
                        insert_idx = last_page_idx + 1

                if insert_idx is not None:
                    sc.steps.insert(
                        insert_idx,
                        TestStep(
                            step_type="And",
                            page_slug=slug,
                            action_description=f"User clicks wizard progression button '{btn_dt}'",
                            target_locator=f"[data-test='{btn_dt}']",
                            test_data="",
                        ),
                    )
                    page_locs += f" [data-test='{btn_dt}']"

def generate_scenarios_node(state: QAState) -> dict:
    feature_source = state.get("feature_source")
    raw_reqs = state.get("raw_requirements", "")

    if not raw_reqs and feature_source and os.path.exists(feature_source):
        with open(feature_source, "r", encoding="utf-8") as f:
            raw_reqs = f.read()

    if not raw_reqs:
        raise ValueError("No BDD requirements found in state['raw_requirements'] or state['feature_source'].")

    dom_registry = state.get("dom_registry") or {}
    if not dom_registry and state.get("compressed_dom"):
        dom_registry["current_page"] = state["compressed_dom"]
    if not dom_registry:
        dom_registry = load_dom_registry_from_disk()

    if not dom_registry:
        raise ValueError("No audited compressed DOMs available in state['dom_registry'] or 'compressed_html/'.")

    formatted_dom_sections = []
    for slug, html in dom_registry.items():
        if slug in SKIP_SLUGS:
            continue
        compact_locators = _extract_compact_locators(html)
        formatted_dom_sections.append(f"--- PAGE SLUG: '{slug}' ---\n{compact_locators}\n")

    api_spec = state.get("api_spec") or {}
    if api_spec:
        formatted_dom_sections.append(f"--- BACKEND API SPECIFICATION ---\n{json.dumps(api_spec, indent=2)}\n")

    combined_dom_context = "\n".join(formatted_dom_sections)
    feedback = state.get("scenario_audit_feedback", "")

    chain = get_scenario_generator_prompt() | get_llm().with_structured_output(TestSuitePlan)

    feature_blocks = [
        block.strip()
        for block in re.split(r"(?=^\s*(?:@[^\n]+\n\s*)*Feature:)", raw_reqs, flags=re.MULTILINE)
        if "Feature:" in block
    ]
    if not feature_blocks:
        feature_blocks = [raw_reqs]

    all_scenarios: List[ExpandedScenario] = []
    prev_plan = state.get("structured_test_plan") or {}
    prev_scenarios_list = prev_plan.get("scenarios", [])

    with get_openai_callback() as cb:
        for feature_text in feature_blocks:
            feat_match = re.search(r"Feature:\s*(.+)", feature_text)
            feat_title = feat_match.group(1).strip() if feat_match else ""
            matching_prev = [s for s in prev_scenarios_list if s.get("feature_name", "").strip() == feat_title]

            per_feature_feedback = ""
            if feedback:
                per_feature_feedback = (
                    f"=== FIX THESE SCENARIO AUDIT ERRORS FROM PREVIOUS RUN ===\n{feedback}\n\n"
                    f"=== YOUR PREVIOUS {len(matching_prev)} SCENARIOS FOR '{feat_title}' (RETURN ALL {len(matching_prev)} SCENARIOS PATCHED) ===\n"
                    f"{json.dumps(matching_prev, indent=2)}\n\n"
                    f"CRITICAL RETRY RULES:\n"
                    f"1. Return ALL {len(matching_prev)} scenarios for '{feat_title}'—do NOT omit or merge any scenario from the JSON above.\n"
                    f"2. NEVER invent `product-01...` data-test ULIDs; leave `target_locator` as `\"\"` when selecting a product by visible name.\n"
                    f"3. Keep sequential `And [checkout]` steps for `[data-test='proceed-1']` and `[data-test='proceed-3']` BEFORE later wizard steps.\n\n"
                )

            partial_plan: TestSuitePlan = chain.invoke({
                "audit_feedback_section": per_feature_feedback,
                "combined_dom_context": combined_dom_context,
                "raw_requirements": feature_text,
            })
            all_scenarios.extend(partial_plan.scenarios)

        _inject_missing_wizard_steps(all_scenarios, dom_registry)

        for i, sc in enumerate(all_scenarios, start=1):
            sc.scenario_id = f"TC_{i:03d}"

        test_plan = TestSuitePlan(scenarios=all_scenarios)

        print(f"  [ScenarioGen] Tokens: {cb.total_tokens:,} (In: {cb.prompt_tokens:,}, Out: {cb.completion_tokens:,}) | Cost: ${cb.total_cost:.5f}")

    # Build clean human-readable output for logs / review
    formatted_lines = []
    current_feature = None
    for sc in test_plan.scenarios:
        if sc.feature_name != current_feature:
            current_feature = sc.feature_name
            formatted_lines.append(f"\nFeature: {current_feature}\n")
            
        formatted_lines.append(f"  [{sc.scenario_id}] ({sc.category}) Scenario: {sc.title}")
        formatted_lines.append(f"  Pages: {' -> '.join(sc.pages_involved)}")
        for step in sc.steps:
            formatted_lines.append(
                f"    {step.step_type} [{step.page_slug}]: {step.action_description} "
                f"| Locator: `{step.target_locator}`"
                + (f" | Data: `{step.test_data}`" if step.test_data else "")
            )
        formatted_lines.append("")

    return {
        "dom_registry": dom_registry,
        "raw_requirements": raw_reqs,
        "expanded_scenarios": "\n".join(formatted_lines),
        "structured_test_plan": test_plan.model_dump(),
        "retry_count": state.get("retry_count", 0) + 1,
    }

