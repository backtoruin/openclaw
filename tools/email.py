"""
Email tool — placeholder with triage logic via Claude Haiku.
Wire up Gmail or IMAP credentials in .env to activate real fetching.
"""
from tools.router import ask


def triage_emails(raw_emails: list[dict]) -> dict:
    """
    Given a list of email dicts (from, subject, snippet), return priority triage.
    Uses Haiku — fast and cheap.
    """
    if not raw_emails:
        return {"error": "No emails provided"}

    formatted = "\n".join(
        f"{i+1}. From: {e.get('from','?')} | Subject: {e.get('subject','?')} | {e.get('snippet','')}"
        for i, e in enumerate(raw_emails)
    )

    result = ask(
        prompt=f"Triage these emails. For each: mark as urgent/normal/low, suggest action (reply/archive/read later).\n\n{formatted}",
        force_model="claude-haiku-4-5-20251001",
    )
    return result


def draft_reply(original_email: dict, instructions: str) -> dict:
    """Draft a reply to an email. Uses Sonnet for quality."""
    context = (
        f"From: {original_email.get('from','?')}\n"
        f"Subject: {original_email.get('subject','?')}\n"
        f"Body: {original_email.get('body','(no body)')}"
    )
    result = ask(
        prompt=f"Draft a reply to this email. Instructions: {instructions}",
        force_model="claude-sonnet-4-6",
        context=context,
    )
    return result


def summarize_thread(emails: list[dict]) -> dict:
    """Summarize an email thread. Uses Haiku."""
    thread = "\n---\n".join(
        f"From: {e.get('from','?')}\n{e.get('body', e.get('snippet',''))}"
        for e in emails
    )
    return ask(
        prompt="Summarize this email thread in 3 bullet points. Highlight any action items.",
        force_model="claude-haiku-4-5-20251001",
        context=thread,
    )
