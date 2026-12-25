from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from .state import QAState
from .nodes import (fetch_html_node, 
                    compress_dom_node, 
                    audit_compression_node, 
                    audit_scenarios_node, 
                    generate_scenarios_node,
                    generate_automation_code_node,
                    audit_and_run_automation_node,)


def route_after_audit(state: QAState) -> str:
        if state["audit_passed"]:
            return "approved"  # Next node in your pipeline
        if state.get("retry_count", 0) >= 3:
            return "max_retries_reached"  # Stop retrying after 3 attempts
        return "retry"


dom_builder = StateGraph(QAState)

dom_builder.add_node("fetch_html", fetch_html_node)
dom_builder.add_node("compress_dom", compress_dom_node)
dom_builder.add_node("audit_compression", audit_compression_node)

dom_builder.add_edge(START, "fetch_html")
dom_builder.add_edge("fetch_html", "compress_dom")
dom_builder.add_edge("compress_dom", "audit_compression")

dom_builder.add_conditional_edges(
    "audit_compression",
    route_after_audit,
    {
        "approved": END,
        "max_retries_reached": END,
        "retry": "compress_dom",
    }
)

dom_audit_graph = dom_builder.compile(checkpointer=MemorySaver())

def route_after_scenario_audit(state: QAState) -> str:
    if state.get("scenario_audit_passed"):
        return "approved"
    if state.get("retry_count", 0) < 3:  # Max 2 retries (3 total LLM calls)
        print(f"  [Self-Heal] Scenario Audit failed (Attempt {state.get('retry_count', 0)}/2). Retrying ScenarioGen with feedback...")
        return "retry"
    return "max_retries_reached"

synthesis_builder = StateGraph(QAState)

synthesis_builder.add_node("generate_scenarios", generate_scenarios_node)
synthesis_builder.add_node("audit_scenarios", audit_scenarios_node)

synthesis_builder.add_edge(START, "generate_scenarios")
synthesis_builder.add_edge("generate_scenarios", "audit_scenarios")

synthesis_builder.add_conditional_edges(
    "audit_scenarios",
    route_after_scenario_audit,
    {
        "approved": END,
        "max_retries_reached": END,
        "retry": "generate_scenarios",
    }
)

qa_synthesis_graph = synthesis_builder.compile(checkpointer=MemorySaver())

# --- STAGE 3: Playwright TS Code Generator & Execution Audit ---
def route_after_code_audit(state: QAState) -> str:
    if state.get("code_audit_passed"):
        return "approved"
    if state.get("retry_count", 0) >= 4:  # Max 2 self-healing retries
        return "max_retries_reached"
    return "retry"

auto_builder = StateGraph(QAState)

auto_builder.add_node("generate_code", generate_automation_code_node)
auto_builder.add_node("audit_and_run", audit_and_run_automation_node)

auto_builder.add_edge(START, "generate_code")
auto_builder.add_edge("generate_code", "audit_and_run")

auto_builder.add_conditional_edges(
    "audit_and_run",
    route_after_code_audit,
    {
        "approved": END,
        "max_retries_reached": END,
        "retry": "generate_code",
    }
)

automation_graph = auto_builder.compile(checkpointer=MemorySaver())


