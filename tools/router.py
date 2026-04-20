"""
Model router: Haiku for fast/cheap tasks, Sonnet for complex reasoning.
Uses prompt caching on the system prompt to reduce costs on repeated calls.
"""
import os
import anthropic

HAIKU = "claude-haiku-4-5-20251001"
SONNET = "claude-sonnet-4-6"

# Tasks that warrant Sonnet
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
Always tell Michael which model handled his request (haiku or sonnet) so he can track costs."""


def _pick_model(prompt: str, force: str | None = None) -> str:
    if force:
        return force
    words = set(prompt.lower().split())
    if words & COMPLEX_KEYWORDS:
        return SONNET
    if len(prompt) > 400:
        return SONNET
    return HAIKU


def ask(prompt: str, force_model: str | None = None, context: str = "") -> dict:
    """Route prompt to cheapest capable model. Returns response + model used."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return {"error": "ANTHROPIC_API_KEY not set in environment"}

    client = anthropic.Anthropic(api_key=api_key)
    model = _pick_model(prompt, force_model)

    messages = []
    if context:
        messages.append({"role": "user", "content": f"Context:\n{context}\n\n{prompt}"})
    else:
        messages.append({"role": "user", "content": prompt})

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},  # prompt caching
            }
        ],
        messages=messages,
    )

    return {
        "model": model,
        "response": response.content[0].text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }
