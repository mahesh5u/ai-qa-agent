import os
import subprocess
from google import genai
from state import QAState

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def generate_test_cases_node(state: QAState) -> QAState:
    prompt = f"""
    You are a Senior Quality Engineer. Read the following requirement and generate detailed test cases in Gherkin syntax.
    Requirement:
    {state['requirement_text']}
    """
    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    return {"generated_test_cases": response.text}

def human_approval_gate(state: QAState) -> QAState:
    # In production API flows, this node pauses until an external approval webhook updates the state.
    return state

def execute_automation_node(state: QAState) -> QAState:
    script_prompt = f"""
    Convert the following test cases into an executable Python Playwright test script (sync API).
    Only return raw executable Python code without markdown code blocks.
    Test Cases:
    {state['generated_test_cases']}
    """
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=script_prompt)
    script_content = resp.text.replace("```python", "").replace("```", "").strip()
    
    with open("test_execution.py", "w") as f:
        f.write(script_content)
        
    try:
        result = subprocess.run(["python", "test_execution.py"], capture_output=True, text=True, timeout=60)
        logs = result.stdout + "\n" + result.stderr
        passed = (result.returncode == 0)
    except Exception as e:
        logs = str(e)
        passed = False
        
    return {"automation_script": script_content, "execution_logs": logs, "test_passed": passed}

def triage_defects_node(state: QAState) -> QAState:
    prompt = f"""
    Analyze the following failed test logs and provide a concise bug triage report with root cause analysis:
    {state['execution_logs']}
    """
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    return {"triage_summary": resp.text}