import os
import glob
import json
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from manual.graph import dom_audit_graph, qa_synthesis_graph, automation_graph
from manual.nodes.Live_Explorer import explore_live_flows_node

load_dotenv()

BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:4200").rstrip("/")

PAGES = [
    f"{BASE_URL}/",
    f"{BASE_URL}/auth/login",
    f"{BASE_URL}/auth/register",
    f"{BASE_URL}/contact",
    f"{BASE_URL}/product/detail",
    f"{BASE_URL}/checkout",
    f"{BASE_URL}/privacy",
    f"{BASE_URL}/account/profile",
    f"{BASE_URL}/account",
    f"{BASE_URL}/category/power-tools",
]

FEATURE_FILE_PATH = "features/toolshop_e2e.feature"


def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def get_page_slug(url: str) -> str:
    """Converts URL path into a clean filename (e.g., '/auth/login' -> 'auth_login')."""
    path = urlparse(url).path.strip("/")
    return path.replace("/", "_").replace("-", "_") if path else "home"


if __name__ == "__main__":
    os.makedirs("compressed_html", exist_ok=True)
    dom_registry = {}
    all_audits_passed = True

    # --- STAGE 1: DOM Compression & Audit ---
    for target_url in PAGES:
        slug = get_page_slug(target_url)
        file_path = f"compressed_html/page_{slug}.html"

        if os.path.exists(file_path):
            print("=" * 50)
            print(f"Cached: {target_url} -> Loaded {file_path}")
            dom_registry[slug] = read_file(file_path)
            continue

        config = {"configurable": {"thread_id": f"page-run-{slug}"}}
        result = dom_audit_graph.invoke(
            {
                "target_url": target_url,
                "retry_count": 0,
                "audit_passed": False,
                "missing_elements": [],
                "audit_feedback": "",
            },
            config=config,
        )

        raw_len = len(result["raw_html"])
        comp_len = len(result["compressed_dom"])
        reduction = ((raw_len - comp_len) / raw_len) * 100 if raw_len else 0

        print("=" * 50)
        print(f"Page: {target_url} ({slug}.html)")
        print(f"  Raw: {raw_len:,} -> {comp_len:,} chars -> Compressed: {comp_len:,} chars ({reduction:.1f}% reduction)\n")
        print("=== AUDIT REPORT ===")
        print(f"Audit Passed   : {result['audit_passed']}")
        print(f"Attempts Used  : {result.get('retry_count', 1)}")
        print(f"Feedback       : {result['audit_feedback']}")

        if result["missing_elements"]:
            print("Missing Items  :")
            for item in result["missing_elements"]:
                print(f"  - {item}")

        if not result["audit_passed"]:
            print(f"\nFAIL-FAST STOP: Audit failed on {slug}. Fix compressor before generating scenarios.")
            all_audits_passed = False
            break

        pretty_html = BeautifulSoup(result["compressed_dom"], "html.parser").prettify()
        dom_registry[slug] = pretty_html
        write_file(file_path, pretty_html)

    # --- STAGE 2: BDD Scenario Synthesis & Audit ---
    if all_audits_passed:
        SCENARIOS_OUTPUT_DIR = "generated_scenarios"
        plan_cache_path = os.path.join(SCENARIOS_OUTPUT_DIR, "structured_test_plan.json")
        scenarios_cache_path = os.path.join(SCENARIOS_OUTPUT_DIR, "expanded_scenarios.feature")

        if os.path.exists(plan_cache_path) and os.path.exists(scenarios_cache_path):
            print("\n" + "=" * 50)
            print(f"Cached: Loading existing scenarios from {plan_cache_path}")
            test_plan = json.loads(read_file(plan_cache_path))
        else:
            feature_files = sorted(glob.glob("requirements/*.feature"))
            if not feature_files and os.path.exists(FEATURE_FILE_PATH):
                feature_files = [FEATURE_FILE_PATH]

            if not feature_files:
                raise FileNotFoundError("No .feature files found in 'requirements/' or FEATURE_FILE_PATH.")

            combined_reqs = "\n\n".join(read_file(p) for p in feature_files)
            api_specs = [read_file(p) for p in sorted(glob.glob("requirements/*.json"))]
            if api_specs:
                combined_reqs += "\n\n=== BACKEND API SPECIFICATION ===\n" + "\n\n".join(api_specs)

            print("\n" + "=" * 50)
            print("All pages verified. Generating multi-page BDD scenarios...\n")

            final_state = qa_synthesis_graph.invoke(
                {
                    "dom_registry": dom_registry,
                    "raw_requirements": combined_reqs,
                    "retry_count": 0,
                    "scenario_audit_passed": False,
                    "scenario_audit_feedback": "",
                },
                config={"configurable": {"thread_id": "scenario-gen-run-1"}},
            )
            print(f"Scenario Audit Passed : {final_state.get('scenario_audit_passed')}")
            print(f"Scenario Audit Notes  : {final_state.get('scenario_audit_feedback')}\n")

            if not final_state.get("scenario_audit_passed"):
                print("FAIL-FAST STOP: Scenario audit failed. Fix generator before generating code.")
                raise SystemExit(1)

            test_plan = final_state["structured_test_plan"]
            write_file(scenarios_cache_path, final_state["expanded_scenarios"])
            write_file(plan_cache_path, json.dumps(test_plan, indent=2))
            print(f"Saved {len(test_plan['scenarios'])} audited scenarios.")

        # --- STAGE 3: Playwright TS POM Code Generation & Execution Audit ---
        print("\n" + "=" * 50)
        existing_specs = sorted(glob.glob("automation/tests/*.spec.ts"))
        if existing_specs:
            print(f"Cached: Found existing Playwright specs ({len(existing_specs)} files): {existing_specs}")
            print("Skipping LLM code generation. Run `npx playwright test` inside `automation/` to re-execute.")
        else:
            print("\n" + "=" * 50)
            print("Exploring live browser flows via ARIA snapshots...")
            trace_state = explore_live_flows_node({
                "structured_test_plan": test_plan,
            })

            print("Generating & executing Playwright TypeScript POM suite...\n")
            auto_state = automation_graph.invoke(
                {
                    "dom_registry": dom_registry,
                    "structured_test_plan": test_plan,
                    "live_trace": trace_state.get("live_trace", ""),
                    "retry_count": 0,
                    "code_audit_passed": False,
                    "code_audit_feedback": "",
                },
                config={"configurable": {"thread_id": "automation-gen-run-1"}},
            )


            print("\n=== PLAYWRIGHT EXECUTION AUDIT ===")
            print(f"All Tests Passed : {auto_state.get('code_audit_passed')}")
            print(f"Summary          : {auto_state.get('test_execution_summary')}")
            print(f"Details          : {auto_state.get('code_audit_feedback')}")
