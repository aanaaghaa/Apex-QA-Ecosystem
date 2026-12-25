import os
import json
from typing import List, Literal
from pydantic import BaseModel, Field
from playwright.sync_api import sync_playwright
from ..state import QAState
from ..config import get_llm

TRACE_CACHE_PATH = "generated_scenarios/live_exploration_trace.json"

class BrowserAction(BaseModel):
    done: bool = Field(description="True if all steps of the flow are completed or verified.")
    action: Literal["goto", "click", "fill", "select", "wait"] = Field(default="wait")
    selector: str = Field(default="", description="Playwright CSS or role selector visible in the ARIA snapshot")
    value: str = Field(default="", description="URL for goto, text for fill, or option label/value for select")
    observation: str = Field(description="What changed on screen after the previous step (e.g., revealed button, dropdown options, confirmation element)")

EXPLORER_PROMPT = """You are a live Playwright browser agent exploring a web application step-by-step to record verified UI interactions.
Given the goal, current URL, and live ARIA accessibility snapshot, output the SINGLE next Playwright action.
- Use exact selectors or visible button/link text from the ARIA snapshot.
- If a `<select>` dropdown is visible, inspect its options and pick a valid visible option.
- If submitting a form reveals a new button (like 'Proceed to checkout') or conditional inputs, interact with them in order.
- Set `done=True` once the final confirmation or target state is visible."""

def explore_live_flows_node(state: QAState) -> dict:
    if os.path.exists(TRACE_CACHE_PATH) and os.path.getsize(TRACE_CACHE_PATH) > 0:
        with open(TRACE_CACHE_PATH, "r", encoding="utf-8") as f:
            cached = json.load(f)
        print(f"  [LiveExplorer] Loaded cached live exploration traces ({len(cached)} flows).")
        return {"live_trace": json.dumps(cached, indent=2)}

    base_url = os.getenv("APP_BASE_URL", "http://localhost:4200")
    test_plan = state.get("structured_test_plan")
    if not test_plan:
        with open("generated_scenarios/structured_test_plan.json", "r", encoding="utf-8") as f:
            test_plan = json.load(f)

    # Pick 1 Positive_E2E scenario per feature to explore live (keeps exploration fast & token-light)
    sample_scenarios = []
    seen_features = set()
    for sc in test_plan.get("scenarios", []):
        feat = sc.get("feature_name", "default")
        if feat not in seen_features and not sc.get("requires_api_seeding"):
            seen_features.add(feat)
            sample_scenarios.append(sc)

    llm = get_llm().with_structured_output(BrowserAction)
    verified_traces = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for sc in sample_scenarios:
            context = browser.new_context(base_url=base_url)
            page = context.new_page()
            page.goto("/")
            steps_summary = "\n".join(f"- {st['action_description']} ({st['target_locator']})" for st in sc.get("steps", []))
            recorded_steps = []

            for step_idx in range(18):
                aria_tree = page.locator("body").aria_snapshot()[:4500]
                selects_info = page.locator("select:visible").evaluate_all(
                    "els => els.map(s => ({id: s.id || s.getAttribute('data-test'), options: Array.from(s.options).map(o => ({v: o.value, t: o.text.trim()}))}))"
                )
                decision: BrowserAction = llm.invoke(
                    f"{EXPLORER_PROMPT}\n\nGOAL SCENARIO: {sc.get('title')}\nPLANNED STEPS:\n{steps_summary}\n\n"
                    f"CURRENT URL: {page.url}\nVISIBLE SELECT OPTIONS: {json.dumps(selects_info)}\n"
                    f"RECORDED SO FAR: {json.dumps(recorded_steps)}\n\nLIVE ARIA SNAPSHOT:\n{aria_tree}"
                )
                if decision.done:
                    recorded_steps.append({"step": step_idx, "status": "VERIFIED_COMPLETE", "observation": decision.observation})
                    break
                try:
                    if decision.action == "goto":
                        page.goto(decision.value)
                    elif decision.action == "click":
                        loc = page.locator(decision.selector).first if decision.selector.startswith("[") or "." in decision.selector or "#" in decision.selector else page.get_by_text(decision.selector).first
                        loc.click(timeout=5000)
                    elif decision.action == "fill":
                        page.locator(decision.selector).first.fill(decision.value, timeout=5000)
                    elif decision.action == "select":
                        page.locator(decision.selector).first.select_option(label=decision.value, timeout=5000)
                    page.wait_for_timeout(500)
                    recorded_steps.append({
                        "action": decision.action,
                        "selector": decision.selector,
                        "value": decision.value,
                        "url_after": page.url,
                        "observation": decision.observation,
                    })
                except Exception as e:
                    recorded_steps.append({"failed_action": decision.action, "selector": decision.selector, "error": str(e)[:200]})
            verified_traces.append({"scenario": sc.get("title"), "verified_actions": recorded_steps})
            context.close()
        browser.close()

    os.makedirs(os.path.dirname(TRACE_CACHE_PATH), exist_ok=True)
    with open(TRACE_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(verified_traces, f, indent=2)
    print(f"  [LiveExplorer] Recorded & cached {len(verified_traces)} verified live flow(s).")
    return {"live_trace": json.dumps(verified_traces, indent=2)}
