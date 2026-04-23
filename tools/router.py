"""
Model router with three modes:
  - local:  Ollama only (no API key needed, fully private)
  - hybrid: Ollama for simple tasks, Claude API for complex ones (cost-conscious)
  - cloud:  Claude API only (Haiku/Sonnet routing)

Mode is selected automatically based on what's available:
  ANTHROPIC_API_KEY set + Ollama running → hybrid
  ANTHROPIC_API_KEY set, no Ollama       → cloud
  No API key, Ollama running             → local
"""
import os
import json
import urllib.request
import urllib.error
import anthropic

HAIKU = "claude-haiku-4-5-20251001"
SONNET = "claude-sonnet-4-6"

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")

COMPLEX_KEYWORDS = {
    "code", "draft", "write", "build", "implement", "debug", "analyze",
    "review", "plan", "strategy", "refactor", "design", "cover letter",
    "resume", "negotiate", "explain", "compare"
}

SYSTEM_PROMPT = """You are OpenClaw, a personal AI assistant for Michael.

Your priorities:
1. Email: triage, summarize, draft replies
2. Reminders: track tasks and deadlines
3. Job search: track applications, draft cover letters, prep for interviews
4. Ideas & code: help build projects using Claude Code

Be direct and concise. When you don't have enough context, ask one clarifying question.
Always tell Michael which model handled his request so he can track costs/usage."""


def _ollama_available() -> bool:
    try:
        req = urllib.request.Request(f"{OLLAMA_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=2):
            return True
    except Exception:
        return False


def _ask_ollama(prompt: str, context: str = "") -> dict:
    full_prompt = f"{SYSTEM_PROMPT}\n\n"
    if context:
        full_prompt += f"Context:\n{context}\n\n"
    full_prompt += prompt

    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": full_prompt,
        "stream": False,
    }).encode()

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())

    return {
        "model": f"ollama:{OLLAMA_MODEL}",
        "response": data.get("response", ""),
        "input_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
    }


def _ask_claude(prompt: str, force_model: str | None, context: str) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)

    if force_model:
        model = force_model
    else:
        words = set(prompt.lower().split())
        model = SONNET if (words & COMPLEX_KEYWORDS or len(prompt) > 400) else HAIKU

    content = f"Context:\n{context}\n\n{prompt}" if context else prompt
    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": content}],
    )
    return {
        "model": model,
        "response": response.content[0].text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def _mode() -> str:
    has_key = bool(os.getenv("ANTHROPIC_API_KEY"))
    has_ollama = _ollama_available()
    if has_key and has_ollama:
        return "hybrid"
    if has_key:
        return "cloud"
    if has_ollama:
        return "local"
    return "none"


def ask(prompt: str, force_model: str | None = None, context: str = "") -> dict:
    """Route prompt to the best available backend. Returns response + model used."""
    mode = _mode()

    if mode == "none":
        return {"error": "No AI backend available. Set ANTHROPIC_API_KEY or start Ollama."}

    if mode == "local":
        return _ask_ollama(prompt, context)

    if mode == "cloud":
        return _ask_claude(prompt, force_model, context)

    # hybrid: use Ollama for simple tasks, Claude for complex ones
    # (force_model targeting a Claude model always goes to Claude)
    if force_model and force_model in (HAIKU, SONNET):
        return _ask_claude(prompt, force_model, context)

    words = set(prompt.lower().split())
    is_complex = bool(words & COMPLEX_KEYWORDS) or len(prompt) > 400
    if is_complex:
        return _ask_claude(prompt, force_model, context)
    return _ask_ollama(prompt, context)
