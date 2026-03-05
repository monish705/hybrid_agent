import os
import base64
import json
import time
import subprocess
from io import BytesIO
from typing import List, Dict, Any

try:
    import pyautogui
except ImportError:
    print("Warning: pyautogui not found. GUI actions will be mocked.")
    pyautogui = None

try:
    from groq import Groq
except ImportError:
    print("Error: groq library not found. Please install it with 'pip install groq'.")
    exit(1)

try:
    # COMPONENT 1: Open Interpreter (Code Path)
    from interpreter import interpreter
    # Configure it
    interpreter.auto_run = True  # Don't ask for confirmation
    interpreter.local = True      # Run locally, not cloud
except ImportError:
    print("Warning: interpreter (Open Interpreter) not found. Using basic terminal fallback.")
    interpreter = None

class GroqBashAgent:
    """A smarter fallback for Open Interpreter using Groq to generate terminal commands"""
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.model = "meta-llama/llama-4-scout-17b-16e-instruct" # Using the same model for consistency

    def chat(self, task: str):
        print(f"🤖 Bash Agent tackling task: {task}")
        history = []
        for step in range(10):  # Cap at 10 steps
            prompt = f"""You are a Windows terminal agent. Task: {task}
Your current working directory is: {os.getcwd()}
Previous commands and outputs: {history}

What is the next command to run? 
Respond ONLY with JSON:
{{
    "observation": "what you see or have done",
    "reasoning": "why you are running this command",
    "command": "the shell command to run",
    "done": true/false // list if the overall task is finished
}}"""
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.0
                )
                action = json.loads(completion.choices[0].message.content)
                print(f"Observation: {action.get('observation', 'N/A')}")
                print(f"Reasoning: {action.get('reasoning', 'N/A')}")
                
                if action.get('done'):
                    print("Bash Agent: Task completed.")
                    return {"success": True}
                
                cmd = action.get('command')
                if cmd:
                    print(f"Running: {cmd}")
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                    output = result.stdout + result.stderr
                    print(f"Output: {output[:200]}..." if len(output) > 200 else f"Output: {output}")
                    history.append({"command": cmd, "output": output})
                else:
                    break
            except Exception as e:
                print(f"Bash Agent Error: {e}")
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Max steps reached"}

class VLMController:
    """Vision-based GUI control using Groq Llama 4 Scout"""
    
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.model = "meta-llama/llama-4-scout-17b-16e-instruct"
        
    def execute_gui_task(self, task: str, max_steps: int = 30):
        """Execute a task that requires GUI interaction"""
        history = []
        
        for step in range(max_steps):
            print(f"\n--- GUI Step {step + 1} ---")
            
            # 1. Capture screen
            screenshot = self._screenshot()
            if not screenshot:
                return {"success": False, "error": "Failed to capture screenshot"}
            
            # 2. Ask VLM what to do
            action = self._ask_vlm(screenshot, task, history)
            
            obs = action.get('observation', 'N/A')
            reason = action.get('reasoning', 'N/A')
            act_type = action.get('type', 'N/A')
            x, y = action.get('x', 0), action.get('y', 0)
            text = action.get('text', '')
            
            print(f"Observation: {obs}")
            print(f"Reasoning: {reason}")
            print(f"Action: {act_type} (x={x}, y={y}, text='{text}')")
            
            # 3. Execute the primitive action
            if not pyautogui:
                print(f"(Simulated Action: {act_type})")
            else:
                try:
                    if act_type == 'mouse_move':
                        pyautogui.moveTo(x, y, duration=0.2)
                    elif act_type == 'click':
                        pyautogui.click(x, y)
                    elif act_type == 'type':
                        pyautogui.click(x, y) # Click to focus
                        time.sleep(0.1)
                        pyautogui.write(text, interval=0.01)
                    elif act_type == 'press':
                        keys = action.get('keys', [])
                        if isinstance(keys, list) and len(keys) > 0:
                            pyautogui.hotkey(*keys)
                        elif isinstance(keys, str):
                            pyautogui.press(keys)
                    elif act_type == 'done':
                        print("Task marked as COMPLETED by VLM.")
                        return {"success": True}
                except Exception as e:
                    print(f"Action execution error: {e}")
            
            # 4. Record what happened
            history.append(action)
            time.sleep(1.0)
        
        return {"success": False, "error": "Max steps reached"}
    
    def _ask_vlm(self, screenshot, task, history):
        """Ask Groq Llama 4 Scout what to do next"""
        
        prompt = f"""You are controlling a Windows computer to: {task}
Screen Resolution: {screenshot.width}x{screenshot.height}
Previous actions: {history}

Look at the current screenshot. What should you do next? 
Respond ONLY with JSON.

Schema:
{{
    "observation": "...",
    "reasoning": "...",
    "type": "mouse_move|click|type|press|done",
    "x": int, "y": int, "text": "...", "keys": ["..."]
}}"""

        base64_image = self._encode_screenshot(screenshot)
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                    ]
                }],
                temperature=0.0,
                response_format={"type": "json_object"}
            )
            return json.loads(completion.choices[0].message.content)
        except Exception as e:
            return {"type": "done", "observation": f"Error: {e}", "reasoning": "Stopping"}
    
    def _screenshot(self):
        return pyautogui.screenshot() if pyautogui else None
    
    def _encode_screenshot(self, img):
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()

class HybridAgent:
    """Routes tasks between Open Interpreter (or Bash fallback) and VLM Controller"""
    
    def __init__(self, groq_api_key):
        self.code_executor = interpreter if interpreter else GroqBashAgent(groq_api_key)
        self.gui_executor = VLMController(groq_api_key)
        
    def execute(self, task: str):
        if not task.strip(): return {"success": False, "error": "Empty task"}
        
        # Priority 1: Check for explicit GUI keywords
        if self._needs_gui(task):
            print(f"🖱️  Using GUI path...")
            return self.gui_executor.execute_gui_task(task)
        
        # Priority 2: Use Code Path (Faster, Handles 90%)
        print(f"⚡ Using code path...")
        result = self.code_executor.chat(task)
        
        # Priority 3: If Code Path fails or says it needs visual help, fallback to GUI
        if not result.get('success'):
            print("⚠️  Code path failed. Falling back to GUI path...")
            return self.gui_executor.execute_gui_task(task)
            
        return result
    
    def _needs_gui(self, task: str) -> bool:
        gui_keywords = ['browser', 'website', 'click', 'gui', 'visual', 'screenshot', 'chrome']
        return any(kw in task.lower() for kw in gui_keywords)

# Usage
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    if not GROQ_API_KEY:
        raise ValueError("Please set GROQ_API_KEY in your .env file")
        
    agent = HybridAgent(groq_api_key=GROQ_API_KEY)
    
    print("Hybrid AI Agent System initialized.")
    if not interpreter:
        print("Note: Running in 'Limited Code Mode' (BasicTerminal) as Open Interpreter is not installed.")
    
    while True:
        try:
            user_task = input("\nTask (or 'exit') > ").strip()
            if not user_task:
                continue
            if user_task.lower() in ['exit', 'quit']:
                break
                
            result = agent.execute(user_task)
            print(f"\nResult: {result}")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"An error occurred: {e}")
