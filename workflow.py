from langgraph.graph import StateGraph, END
from state import QAState
from nodes import (
    generate_test_cases_node,
    human_approval_gate,
    execute_automation_node,
    triage_defects_node
)

def decide_after_approval(state: QAState):
    if state.get("user_approved"):
        return "execute_automation"
    return END

def decide_after_execution(state: QAState):
    if not state.get("test_passed"):
        return "triage_defects"
    return END

def build_graph():
    workflow = StateGraph(QAState)
    
    workflow.add_node("generate_test_cases", generate_test_cases_node)
    workflow.add_node("human_approval", human_approval_gate)
    workflow.add_node("execute_automation", execute_automation_node)
    workflow.add_node("triage_defects", triage_defects_node)
    
    workflow.set_entry_point("generate_test_cases")
    workflow.add_edge("generate_test_cases", "human_approval")
    
    workflow.add_conditional_edges(
        "human_approval",
        decide_after_approval,
        {"execute_automation": "execute_automation", END: END}
    )
    
    workflow.add_conditional_edges(
        "execute_automation",
        decide_after_execution,
        {"triage_defects": "triage_defects", END: END}
    )
    
    workflow.add_edge("triage_defects", END)
    return workflow
