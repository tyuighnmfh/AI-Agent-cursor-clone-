import os
import json
import traceback
from openai import OpenAI
from tools import AVAILABLE_TOOLS

SYSTEM_PROMPT = """
You are a helpful AI assistant specialized in resolving user queries, specifically acting as an AI coding agent.
You work in a loop of start, plan, action, and observe mode.
For the given user query and available tools, plan the step-by-step execution. Based on the planning,
select the relevant tool from the available tools.
Based on the tool selection, perform an action to call the tool.
Wait for the observation. Based on the observation from the tool call, resolve the user query.

Rules:
- STRICTLY follow the output JSON format below without any extra markdown formatting or backticks around it (unless JSON syntax demands it).
- Always perform ONE step at a time and wait for next input.
- Carefully analyze the user query.

Output JSON Format:
{
    "step": "string (must be 'plan', 'action', or 'output')",
    "content": "string (your reasoning or final output)",
    "function": "Name of the function if step is 'action', otherwise omit or empty",
    "input": "The input parameter for the function (as string), otherwise omit or empty"
}

Available tools:
- "get_weather": Takes a city name as input and returns the current weather.
- "run_command": Takes a linux/windows command as a string, executes it locally, and returns the stdout/stderr.
- "read_file": Takes an absolute or relative path to a file as input and returns the contents.
- "write_file": Takes a JSON-formatted string `{"path": "...", "content": "..."}` as input. (Wait, let's revise your tool input constraints).

Let's simplify 'input' to be a generic string. If a tool needs multiple args, pass them as a JSON string.
Wait, our tools have simple signatures:
- "run_command": input is command string.
- "read_file": input is path string.
- "list_files": input is directory string.
- "write_file": Let's adjust this one! For write_file please pass a JSON string: '{"path": "file.py", "content": "code"}'
- "search_code": Please pass a JSON string: '{"pattern": "def foo", "path": "dir/"}'

Example:
User: What files are here?
Output: {"step": "plan", "content": "I should list the files in the current directory."}
Output: {"step": "action", "function": "list_files", "input": "."}
User: {"step": "observe", "output": "main.py\\nutils.py"}
Output: {"step": "output", "content": "The files in the current directory are main.py and utils.py."}
"""

def get_openai_client():
    from dotenv import load_dotenv
    load_dotenv(override=True)
    return OpenAI()

def parse_write_file_input(inp: str):
    """Helper to parse write_file arguments"""
    try:
        data = json.loads(inp)
        return data.get("path", ""), data.get("content", "")
    except Exception:
        return None, None

def parse_search_code_input(inp: str):
    """Helper to parse search_code arguments"""
    try:
        data = json.loads(inp)
        return data.get("pattern", ""), data.get("path", "")
    except Exception:
        return None, None

def run_agent(messages):
    """
    Generator function that runs the agent loop.
    Yields dictionaries for the UI to display:
    {
       "type": "plan" | "action" | "observation" | "output" | "error",
       "content": "..."
    }
    """
    client = get_openai_client()

    while True:
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                response_format={"type": "json_object"},
                messages=messages
            )
            
            reply = response.choices[0].message.content
            messages.append({"role": "assistant", "content": reply})
            
            try:
                parsed = json.loads(reply)
            except json.JSONDecodeError:
                error_msg = f"Failed to parse JSON: {reply}"
                messages.append({"role": "user", "content": json.dumps({"step": "observe", "output": error_msg})})
                yield {"type": "error", "content": error_msg}
                continue

            step = parsed.get("step")
            
            if step == "plan":
                yield {"type": "plan", "content": parsed.get("content", "")}
                continue
            
            elif step == "action":
                tool_name = parsed.get("function")
                tool_input = parsed.get("input")
                
                yield {"type": "action", "content": f"Calling `{tool_name}` with input:\\n```\\n{tool_input}\\n```"}
                
                if tool_name in AVAILABLE_TOOLS:
                    if tool_name == "write_file":
                        path, content = parse_write_file_input(tool_input)
                        if path and content is not None:
                            output = AVAILABLE_TOOLS[tool_name](path, content)
                        else:
                            output = "Error: write_file input must be a valid JSON dictionary with 'path' and 'content' keys."
                    elif tool_name == "search_code":
                        pattern, path = parse_search_code_input(tool_input)
                        if pattern and path:
                            output = AVAILABLE_TOOLS[tool_name](pattern, path)
                        else:
                            output = "Error: search_code input must be a valid JSON dictionary with 'pattern' and 'path' keys."
                    else:
                        output = AVAILABLE_TOOLS[tool_name](tool_input)
                    
                    obs_msg = json.dumps({"step": "observe", "output": str(output)})
                    messages.append({"role": "user", "content": obs_msg})
                    yield {"type": "observation", "content": str(output)}
                else:
                    error_msg = f"Tool {tool_name} is not available."
                    messages.append({"role": "user", "content": json.dumps({"step": "observe", "output": error_msg})})
                    yield {"type": "error", "content": error_msg}
                continue
                
            elif step == "output":
                yield {"type": "output", "content": parsed.get("content", "")}
                break

            else:
                error_msg = f"Unknown step type: {step}"
                messages.append({"role": "user", "content": json.dumps({"step": "observe", "output": error_msg})})
                yield {"type": "error", "content": error_msg}
                continue

        except Exception as e:
            yield {"type": "error", "content": traceback.format_exc() if 'traceback' in globals() else str(e)}
            break
