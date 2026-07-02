#!/usr/bin/env python3
"""
Terminal AI Chatbot powered by OpenRouter (free models).

Usage:
    python3 chatbot.py

First run will ask for your OpenRouter API key and save it locally
in config.json (in the same folder as this script), so you only
enter it once.

Commands available while chatting:
    /help          Show this list of commands
    /model         Switch to a different free model
    /models        List available free models
    /reset         Clear conversation history (start fresh)
    /save          Save the conversation to a text file
    /system <txt>  Set/replace the system prompt
    /exit or /quit Leave the chat
"""

import json
import os
import sys
import urllib.request
import urllib.error

# ---------- Paths & constants ----------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")

API_BASE = "https://openrouter.ai/api/v1"
CHAT_URL = f"{API_BASE}/chat/completions"
MODELS_URL = f"{API_BASE}/models"

DEFAULT_MODEL = "meta-llama/llama-3.1-8b-instruct:free"
DEFAULT_SYSTEM_PROMPT = "You are a helpful, friendly personal assistant."

# ---------- Terminal colors (ANSI, no extra dependency needed) ----------

class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"


def supports_color():
    return sys.stdout.isatty()


def colorize(text, color):
    if supports_color():
        return f"{color}{text}{C.RESET}"
    return text


# ---------- Config handling ----------

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def save_config(config):
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)


def get_api_key(config):
    # Priority: environment variable > config file > ask the user
    env_key = os.environ.get("OPENROUTER_API_KEY")
    if env_key:
        return env_key.strip()

    if config.get("api_key"):
        return config["api_key"]

    print(colorize("No OpenRouter API key found.", C.YELLOW))
    print("Get a free key at: https://openrouter.ai/keys")
    key = input("Paste your OpenRouter API key: ").strip()
    if not key:
        print(colorize("An API key is required to continue.", C.RED))
        sys.exit(1)

    config["api_key"] = key
    save_config(config)
    print(colorize(f"Saved to {CONFIG_PATH} (kept only on this machine).", C.DIM))
    return key


# ---------- OpenRouter API calls ----------

def api_request(url, api_key, method="GET", body=None, stream=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")
    # Optional but recommended by OpenRouter for analytics/rate-limit fairness
    req.add_header("HTTP-Referer", "https://localhost")
    req.add_header("X-Title", "Terminal AI Chatbot")

    try:
        return urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {error_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Network error: {e.reason}") from e


def fetch_free_models(api_key):
    """Fetch all models from OpenRouter and keep only the free ones."""
    resp = api_request(MODELS_URL, api_key)
    data = json.loads(resp.read().decode("utf-8"))
    free_models = []
    for m in data.get("data", []):
        pricing = m.get("pricing", {})
        try:
            prompt_price = float(pricing.get("prompt", "1"))
            completion_price = float(pricing.get("completion", "1"))
        except (TypeError, ValueError):
            continue
        if prompt_price == 0 and completion_price == 0:
            free_models.append(m["id"])
    return sorted(free_models)


def stream_chat_completion(api_key, model, messages):
    """Send a chat request with stream=True and yield text chunks as they arrive."""
    body = {
        "model": model,
        "messages": messages,
        "stream": True,
    }
    resp = api_request(CHAT_URL, api_key, method="POST", body=body, stream=True)

    full_text = ""
    for raw_line in resp:
        line = raw_line.decode("utf-8", errors="replace").strip()
        if not line or not line.startswith("data:"):
            continue
        payload = line[len("data:"):].strip()
        if payload == "[DONE]":
            break
        try:
            chunk = json.loads(payload)
        except json.JSONDecodeError:
            continue
        choices = chunk.get("choices", [])
        if not choices:
            continue
        delta = choices[0].get("delta", {})
        piece = delta.get("content")
        if piece:
            full_text += piece
            yield piece
    return full_text


# ---------- Chat commands ----------

HELP_TEXT = f"""
{C.BOLD}Available commands:{C.RESET}
  /help            Show this help
  /model           Switch to a different free model
  /models          List available free models
  /reset           Clear conversation history
  /save [file]     Save conversation to a text file
  /system <text>   Set a new system prompt (resets history)
  /exit or /quit   Leave the chat
"""


def choose_model_interactive(api_key, current_model):
    print(colorize("Fetching free models from OpenRouter...", C.DIM))
    try:
        free_models = fetch_free_models(api_key)
    except RuntimeError as e:
        print(colorize(f"Could not fetch models: {e}", C.RED))
        return current_model

    if not free_models:
        print(colorize("No free models found right now.", C.YELLOW))
        return current_model

    print(colorize("\nFree models available:", C.BOLD))
    for i, m in enumerate(free_models, 1):
        marker = " (current)" if m == current_model else ""
        print(f"  {i:2d}. {m}{marker}")

    choice = input("\nEnter a number to switch (or press Enter to cancel): ").strip()
    if not choice:
        return current_model
    try:
        idx = int(choice)
        if 1 <= idx <= len(free_models):
            return free_models[idx - 1]
    except ValueError:
        pass
    print(colorize("Invalid choice, keeping current model.", C.YELLOW))
    return current_model


def save_conversation(messages, filename=None):
    if not filename:
        filename = "conversation.txt"
    path = os.path.join(SCRIPT_DIR, filename)
    with open(path, "w") as f:
        for msg in messages:
            role = msg["role"].upper()
            f.write(f"{role}:\n{msg['content']}\n\n")
    print(colorize(f"Saved conversation to {path}", C.GREEN))


# ---------- Main loop ----------

def main():
    config = load_config()
    api_key = get_api_key(config)

    model = config.get("last_model", DEFAULT_MODEL)
    system_prompt = DEFAULT_SYSTEM_PROMPT
    messages = [{"role": "system", "content": system_prompt}]

    print(colorize("=" * 60, C.CYAN))
    print(colorize("  Terminal AI Chatbot — powered by OpenRouter", C.BOLD))
    print(colorize(f"  Model: {model}", C.DIM))
    print(colorize("  Type /help for commands, /exit to quit.", C.DIM))
    print(colorize("=" * 60, C.CYAN))

    while True:
        try:
            user_input = input(f"\n{colorize('You:', C.GREEN + C.BOLD)} ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        # --- Handle commands ---
        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd in ("/exit", "/quit"):
                print("Goodbye!")
                break

            elif cmd == "/help":
                print(HELP_TEXT)

            elif cmd == "/models":
                try:
                    free_models = fetch_free_models(api_key)
                    print(colorize("\nFree models available:", C.BOLD))
                    for m in free_models:
                        marker = " (current)" if m == model else ""
                        print(f"  - {m}{marker}")
                except RuntimeError as e:
                    print(colorize(f"Error: {e}", C.RED))

            elif cmd == "/model":
                model = choose_model_interactive(api_key, model)
                config["last_model"] = model
                save_config(config)
                print(colorize(f"Now using: {model}", C.GREEN))

            elif cmd == "/reset":
                messages = [{"role": "system", "content": system_prompt}]
                print(colorize("Conversation history cleared.", C.YELLOW))

            elif cmd == "/save":
                save_conversation(messages, arg if arg else None)

            elif cmd == "/system":
                if arg:
                    system_prompt = arg
                    messages = [{"role": "system", "content": system_prompt}]
                    print(colorize("System prompt updated. History reset.", C.YELLOW))
                else:
                    print(colorize("Usage: /system <your new system prompt>", C.YELLOW))

            else:
                print(colorize(f"Unknown command: {cmd}. Type /help for options.", C.RED))

            continue

        # --- Normal chat message ---
        messages.append({"role": "user", "content": user_input})

        print(f"\n{colorize('AI:', C.CYAN + C.BOLD)} ", end="", flush=True)
        try:
            full_reply = ""
            for piece in stream_chat_completion(api_key, model, messages):
                print(piece, end="", flush=True)
                full_reply += piece
            print()
            if full_reply.strip():
                messages.append({"role": "assistant", "content": full_reply})
            else:
                print(colorize("(no response received — try again or switch model with /model)", C.YELLOW))
                messages.pop()  # remove the user message we couldn't get a reply to
        except RuntimeError as e:
            print(colorize(f"\nError talking to OpenRouter: {e}", C.RED))
            print(colorize("Tip: some free models get rate-limited. Try /model to switch.", C.DIM))
            messages.pop()  # don't keep a message that failed


if __name__ == "__main__":
    main()
