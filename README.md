# 🤖 Hybrid Agent System

![Status](https://img.shields.io/badge/Status-Prototype-orange)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A dual-path autonomous agent capable of solving high-level tasks through either direct system code execution (Terminal/Shell) or Computer Vision-based GUI interaction (`pyautogui`).

The agent uses a large language model (LLM) to route tasks:
1. **Code Path:** Uses `Open Interpreter` (if available) or a sandboxed Python execution environment for rapid, API-level task resolution.
2. **GUI Path:** Uses computer vision and synthetic mouse/keyboard events to interact with legacy applications or web interfaces without APIs.

## 🚀 Getting Started

### Prerequisites
*   Python 3.11+
*   A Groq API Key (for LLM reasoning)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/hybrid-agent.git
   cd hybrid_agent
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

### Usage

Run the agent, and it will drop you into an interactive prompt where you can assign it high-level tasks:

```bash
python main.py
```
*Example prompt: "Open Chrome, go to wikipedia, and search for artificial intelligence."*

## ⚠️ Disclaimer
This is a research prototype. The agent can execute arbitrary shell code on your machine. **Do not run this with `sudo` or Administrator privileges.** Run inside a virtual machine or Docker container if possible.
