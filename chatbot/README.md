# Terminal AI Chatbot (OpenRouter, free models)

A simple, dependency-free Python chatbot that runs in your terminal and talks
to free AI models via [OpenRouter](https://openrouter.ai).

## 1. Get a free OpenRouter API key

1. Go to https://openrouter.ai and sign up (free).
2. Go to https://openrouter.ai/keys and create a new API key.
3. Copy it — you'll paste it in when you first run the chatbot.

No credit card is required to use the free models (their IDs end in `:free`).

## 2. Requirements

- Python 3.8 or newer (check with `python3 --version`)
- No external libraries needed — it only uses Python's built-in modules.

## 3. Run it

From this folder, run:

```bash
python3 chatbot.py
```

The first time you run it, it will ask you to paste your API key. It saves
the key locally in `config.json` (in this same folder) so you won't be asked
again. Never commit or share that file — it contains your key.

If you'd rather not save the key to disk, set it as an environment variable
instead, and the script will use that automatically:

```bash
export OPENROUTER_API_KEY="sk-or-v1-xxxxxxxxxxxxxxxx"
python3 chatbot.py
```

## 4. Using it

Just type a message and press Enter to chat. Responses stream in live, like
ChatGPT.

Commands (type these instead of a message):

| Command             | What it does                                      |
|----------------------|----------------------------------------------------|
| `/help`              | Show the command list                              |
| `/models`            | List all currently free models on OpenRouter       |
| `/model`             | Interactively switch to a different free model     |
| `/reset`             | Clear the conversation history                     |
| `/system <text>`     | Set a new system prompt / persona (resets history)  |
| `/save [filename]`   | Save the conversation to a text file               |
| `/exit` or `/quit`   | Quit                                                |

Example:

```
You: /system You are a sarcastic pirate who gives great advice
System prompt updated. History reset.

You: What should I eat for breakfast?
AI: Arrr, eat eggs like a proper sea dog, or don't, see if I care...
```

## 5. Notes on free models

- OpenRouter's free model list changes over time. Run `/models` any time to
  see what's currently free.
- Free models are often rate-limited (e.g. a certain number of requests per
  minute/day). If one model gives an error or an empty reply, just run
  `/model` and pick a different one.
- The default model is `meta-llama/llama-3.1-8b-instruct:free`. If it's no
  longer available, use `/model` to pick a new default — the chatbot
  remembers your last-used model in `config.json`.

## 6. Customizing

- Change `DEFAULT_MODEL` or `DEFAULT_SYSTEM_PROMPT` at the top of
  `chatbot.py` to set your own defaults.
- Everything is in a single file (`chatbot.py`), so it's easy to read,
  extend, or fork — e.g. add file-reading, tool calls, or a nicer UI.

## Troubleshooting

- **"HTTP 401" error** — your API key is invalid or missing. Delete
  `config.json` and run the script again to re-enter it.
- **"HTTP 429" error** — you've hit a rate limit on that free model. Try
  `/model` to switch, or wait a bit.
- **Empty responses** — some free models are unreliable at peak times.
  Switch models with `/model`.
