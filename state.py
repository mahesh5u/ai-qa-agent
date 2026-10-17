from typing import TypedDict, Optional

class QAState(TypedDict):
    requirement_text: str
    generated_test_cases: str
    user_approved: bool
    automation_script: str
    execution_logs: str
    test_passed: bool
    triage_summary: Optional[str]