from typing import TypedDict, Optional, List, Dict, Any

class QAState(TypedDict):
    target_url: str
    raw_html: Optional[str]
    compressed_dom: Optional[str]
    dom_registry: Optional[Dict[str, str]]
    audit_passed: bool
    missing_elements: List[str]
    audit_feedback: str
    retry_count: int
    scenario_retry_count: int 
    scenario_audit_passed: bool
    scenario_audit_feedback: str

    pom_code: Optional[str]
    test_code: Optional[str]

    feature_source: Optional[str]      # File path (e.g. 'features/login.feature') OR Jira key (e.g. 'QA-101')
    raw_requirements: Optional[str]    # Loaded Gherkin / Jira acceptance criteria
    expanded_scenarios: Optional[str]
    structured_test_plan: Optional[Dict[str, Any]]
    api_spec: Optional[Dict[str, Any]]

    automation_files: Optional[Dict[str, str]]
    code_audit_passed: Optional[bool]
    code_audit_feedback: Optional[str]
    test_execution_summary: Optional[Dict[str, Any]]

    test_execution_summary: Optional[Dict[str, Any]]
    live_trace: Optional[str]

