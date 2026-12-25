import os
import glob
import json
import subprocess
from ..state import QAState

AUTOMATION_DIR = "automation"

def _collect_error_contexts() -> str:
    context_files = sorted(glob.glob("C:/temp/pw-results/**/error-context.md", recursive=True))
    snippets = []
    for path in context_files[:2]:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            snippets.append(f"--- LIVE FAILURE DOM SNAPSHOT ({os.path.basename(os.path.dirname(path))}) ---\n{f.read()[:6000]}")
    return "\n\n".join(snippets)

def audit_and_run_automation_node(state: QAState) -> dict:
    """1. Auto-installs Playwright deps if needed. 2. Runs tsc --noEmit. 3. Runs Playwright & parses results.json."""
    node_modules = os.path.join(AUTOMATION_DIR, "node_modules")
    if not os.path.exists(node_modules):
        print("  Installing @playwright/test and TypeScript in automation/ (one-time setup)...")
        subprocess.run("npm install", cwd=AUTOMATION_DIR, shell=True, check=True)
        subprocess.run("npx playwright install chromium", cwd=AUTOMATION_DIR, shell=True, check=True)

        # Gate 0: Static POM & Anti-Hardcode Code Audit
    files = state.get("automation_files") or {}
    has_pom = any(p.startswith("pages/") and p.endswith(".ts") for p in files)
    has_spec = any(p.startswith("tests/") and p.endswith(".spec.ts") for p in files)
    hardcoded_ulids = [p for p, code in files.items() if "product-01" in code]

    if not has_pom or not has_spec or hardcoded_ulids:
        return {
            "code_audit_passed": False,
            "code_audit_feedback": f"Code structure audit failed (POM={has_pom}, Spec={has_spec}, HardcodedULIDs={hardcoded_ulids}).",
            "test_execution_summary": {"status": "CODE_AUDIT_FAILED"}
        }

       # Gate 1: TypeScript Static Compilation Check (0 tokens)
    tsc_res = subprocess.run(
        "npx tsc --noEmit",
        cwd=AUTOMATION_DIR,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if tsc_res.returncode != 0:
        err_out = ((tsc_res.stdout or "") + "\n" + (tsc_res.stderr or "")).strip()[:2000]
        return {
            "code_audit_passed": False,
            "code_audit_feedback": f"TypeScript compilation failed:\n{err_out}",
            "test_execution_summary": {"status": "COMPILE_ERROR"}
        }

    # Gate 2: Execute Playwright Suite with Standard Reporters (list + html + json)
    print("\n  Executing generated Playwright TypeScript suite...")
    pw_res = subprocess.run(
        "npx playwright test",
        cwd=AUTOMATION_DIR,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    pw_stdout = pw_res.stdout or ""
    print(pw_stdout)


    # Parse Playwright's standard JSON report
    results_json_path = os.path.join(AUTOMATION_DIR, "test-results", "results.json")
    summary = {"passed": 0, "failed": 0, "skipped": 0, "total": 0}
    failure_details = []

    if os.path.exists(results_json_path):
        with open(results_json_path, "r", encoding="utf-8") as f:
            report = json.load(f)
        stats = report.get("stats", {})
        summary["passed"] = stats.get("expected", 0)
        summary["failed"] = stats.get("unexpected", 0)
        summary["skipped"] = stats.get("skipped", 0)
        summary["total"] = summary["passed"] + summary["failed"] + summary["skipped"]

        for suite in report.get("suites", []):
            for sub in suite.get("suites", []) or [suite]:
                for spec in sub.get("specs", []):
                    if not spec.get("ok"):
                        failure_details.append(f"FAILED: {spec.get('title')}")

    passed = pw_res.returncode == 0 and summary["failed"] == 0
    if passed:
        feedback = f"All {summary['passed']}/{summary['total']} Playwright tests passed! HTML Report: automation/playwright-report/index.html"
    else:
        feedback = f"Playwright execution failed:\n{pw_stdout[-2000:]}\n\n{_collect_error_contexts()}"

    return {
        "code_audit_passed": passed,
        "code_audit_feedback": feedback,
        "test_execution_summary": summary
    }
