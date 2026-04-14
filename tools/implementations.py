import os
import subprocess
import glob
import re
import requests

def run_command(cmd: str) -> str:
    """Execute a shell command locally and return its stdout/stderr."""
    # Basic safety guardrails (this checks lowercase words, purely rudimentary)
    lower_cmd = cmd.lower()
    dangerous_keywords = ["rm -rf /", "mkfs", "dd if=", "format c:"]
    if any(keyword in lower_cmd for keyword in dangerous_keywords):
        return f"Error: Command blocked for safety reasons containing dangerous keyword."

    try:
        # Use subprocess to capture output, unlike os.system
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        output = result.stdout
        if result.stderr:
            output += f"\n[STDERR]: {result.stderr}"
        if not output.strip() and result.returncode == 0:
            return "Command executed successfully with no output."
        return output
    except Exception as e:
        return f"failed to execute command: {str(e)}"

def read_file(path: str) -> str:
    """Read contents of a file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file {path}: {str(e)}"

def write_file(path: str, content: str) -> str:
    """Write contents to a file. Overwrites if exists, creates if not."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing to file {path}: {str(e)}"

def list_files(directory: str) -> str:
    """List all files in a directory."""
    try:
        files = glob.glob(os.path.join(directory, "**"), recursive=True)
        files = [f for f in files if os.path.isfile(f)]
        if not files:
            return f"No files found in directory: {directory}"
        return "\n".join(files)
    except Exception as e:
        return f"Error listing files in {directory}: {str(e)}"

def search_code(pattern: str, path: str) -> str:
    """Search for a regex string pattern in a file or directory."""
    try:
        results = []
        regex = re.compile(pattern)
        
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                for i, line in enumerate(f):
                    if regex.search(line):
                        results.append(f"{path}:{i+1}:{line.strip()}")
        elif os.path.isdir(path):
            files = glob.glob(os.path.join(path, "**"), recursive=True)
            files = [f for f in files if os.path.isfile(f)]
            for file in files:
                try:
                    with open(file, "r", encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f):
                            if regex.search(line):
                                results.append(f"{file}:{i+1}:{line.strip()}")
                except Exception:
                    pass
        else:
            return f"{path} is not a valid file or directory"
            
        if not results:
            return "No matches found."
        
        # Limit to first 100 results to avoid massive output
        if len(results) > 100:
            return "\n".join(results[:100]) + f"\n...and {len(results)-100} more matches."
        return "\n".join(results)
    except Exception as e:
        return f"Error searching code: {str(e)}"

def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    try:
        url = f"https://wttr.in/{city}?format=%c+%t"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return f"The weather in {city} is {response.text}"
        return "Something went wrong fetching the weather."
    except Exception as e:
        return f"Error getting weather: {str(e)}"

# Dictionary mapping tool names to actual functions
AVAILABLE_TOOLS = {
    "run_command": run_command,
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "search_code": search_code,
    "get_weather": get_weather,
}
