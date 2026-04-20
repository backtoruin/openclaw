"""
OpenClaw MCP Server — Personal AI Assistant for Michael
Run: python server.py
"""
import json
import os
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

from tools import reminders, jobs, email as email_tools
from tools.router import ask as router_ask

mcp = FastMCP("openclaw")


# ── Ask / Chat ────────────────────────────────────────────────────────────────

@mcp.tool()
def ask(question: str, context: str = "") -> str:
    """
    Ask OpenClaw anything. Routes to Haiku (cheap) or Sonnet (smart) automatically.
    Use for questions, planning, brainstorming, or anything that doesn't fit another tool.
    """
    result = router_ask(prompt=question, context=context)
    if "error" in result:
        return result["error"]
    return f"[{result['model']}] {result['response']}\n(tokens: {result['input_tokens']} in / {result['output_tokens']} out)"


# ── Reminders ─────────────────────────────────────────────────────────────────

@mcp.tool()
def add_reminder(message: str, due: str = "") -> str:
    """
    Add a reminder. 'due' is a human-readable date/time like '2024-05-01' or 'Friday 3pm'.
    """
    result = reminders.add_reminder(message, due)
    return f"Reminder #{result['id']} set: '{result['message']}' (due: {result['due']})"


@mcp.tool()
def list_reminders(include_done: bool = False) -> str:
    """List all pending reminders. Set include_done=true to see completed ones too."""
    items = reminders.list_reminders(include_done)
    if not items:
        return "No reminders found."
    lines = []
    for r in items:
        status = "✓" if r["done"] else "○"
        due = f" (due: {r['due']})" if r["due"] else ""
        lines.append(f"{status} #{r['id']} {r['message']}{due}")
    return "\n".join(lines)


@mcp.tool()
def complete_reminder(reminder_id: int) -> str:
    """Mark a reminder as done by its ID."""
    result = reminders.complete_reminder(reminder_id)
    if "error" in result:
        return result["error"]
    return f"Done! Reminder #{reminder_id} marked complete."


@mcp.tool()
def delete_reminder(reminder_id: int) -> str:
    """Permanently delete a reminder by its ID."""
    reminders.delete_reminder(reminder_id)
    return f"Reminder #{reminder_id} deleted."


# ── Job Search ────────────────────────────────────────────────────────────────

@mcp.tool()
def add_job(company: str, role: str, url: str = "", notes: str = "") -> str:
    """Track a job opportunity. Status starts as 'interested'."""
    result = jobs.add_job(company, role, url, notes)
    return f"Job #{result['id']} added: {result['role']} at {result['company']} [{result['status']}]"


@mcp.tool()
def list_jobs(status: str = "") -> str:
    """
    List tracked jobs. Filter by status: interested, applied, phone_screen,
    interview, offer, rejected, withdrawn. Leave blank for all active.
    """
    items = jobs.list_jobs(status)
    if not items:
        return "No jobs found."
    lines = []
    for j in items:
        url = f" — {j['url']}" if j["url"] else ""
        notes = f"\n   Notes: {j['notes']}" if j["notes"] else ""
        lines.append(f"#{j['id']} [{j['status'].upper()}] {j['role']} @ {j['company']}{url}{notes}")
    return "\n".join(lines)


@mcp.tool()
def update_job(job_id: int, status: str = "", notes: str = "") -> str:
    """
    Update a job's status or notes. Valid statuses: interested, applied,
    phone_screen, interview, offer, rejected, withdrawn.
    """
    result = jobs.update_job(job_id, status, notes)
    if "error" in result:
        return result["error"]
    return f"Job #{job_id} updated: {result['role']} @ {result['company']} → [{result['status'].upper()}]"


@mcp.tool()
def draft_cover_letter(company: str, role: str, job_description: str, your_background: str) -> str:
    """Draft a tailored cover letter using Sonnet."""
    result = router_ask(
        prompt=(
            f"Write a compelling, concise cover letter for this role. "
            f"Match the candidate's background to the job requirements. "
            f"Keep it under 300 words. No fluff.\n\n"
            f"Company: {company}\nRole: {role}\n"
            f"Job description: {job_description}\n"
            f"My background: {your_background}"
        ),
        force_model="claude-sonnet-4-6",
    )
    if "error" in result:
        return result["error"]
    return result["response"]


# ── Email ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def triage_emails(emails_json: str) -> str:
    """
    Triage a batch of emails. Pass a JSON array of objects with keys:
    'from', 'subject', 'snippet'. Uses Haiku (cheap).

    Example: '[{"from":"boss@co.com","subject":"Urgent","snippet":"Call me"}]'
    """
    try:
        email_list = json.loads(emails_json)
    except json.JSONDecodeError:
        return "Invalid JSON. Pass an array like: [{\"from\":\"...\",\"subject\":\"...\",\"snippet\":\"...\"}]"

    result = email_tools.triage_emails(email_list)
    if "error" in result:
        return result["error"]
    return f"[{result['model']}]\n{result['response']}"


@mcp.tool()
def draft_email_reply(from_address: str, subject: str, body: str, instructions: str) -> str:
    """
    Draft a reply to an email. Uses Sonnet for quality output.
    instructions: e.g. 'decline politely', 'confirm meeting', 'ask for more details'
    """
    result = email_tools.draft_reply(
        {"from": from_address, "subject": subject, "body": body},
        instructions,
    )
    if "error" in result:
        return result["error"]
    return result["response"]


if __name__ == "__main__":
    print("OpenClaw MCP server starting...")
    mcp.run()
