import re
import json
from datetime import datetime

from status_agent.tools import find_job, job_estimate, status_text

try:
    from ai import ask
except ImportError:
    def ask(*args, **kwargs):
        raise RuntimeError("AI service unavailable")

def extract_registration(text):
    pattern = r"\b[A-Z]{2}\s*\d{2}\s*[A-Z]{1,2}\s*\d{4}\b"

    match = re.search(pattern, text.upper())

    if match:
        return re.sub(r"\s+", "", match.group())

    return None

def format_ready_time(ready_at):
    if not ready_at:
        return None

    try:
        dt = datetime.fromisoformat(ready_at)

        return (
            f"{dt:%a} {dt.day} {dt:%b}, "
            f"{dt.hour % 12 or 12}:{dt:%M %p}"
        )

    except (ValueError, TypeError):
        return None
def handle_message(text, phone_last4=None, llm=ask):
    reg_no = extract_registration(text)

    # Use AI only if regex cannot find registration
    if not reg_no:
        try:
            result = llm(
                f"Extract the vehicle registration from: {text}",
                system="Return JSON with key reg_no. Use null if missing.",
                json=True
            )

            if isinstance(result, str):
                result = json.loads(result)

            value = result.get("reg_no")
            if isinstance(value, str):
                reg_no = extract_registration(value)

        except Exception:
            reg_no = None

    if not reg_no:
        return "Please provide your vehicle registration number."

    # Ask for customer verification
    if not phone_last4:
        return "Please provide the last four digits of the phone number on your job card."

    job = find_job(reg_no, phone_last4)

    # Do not reveal details if verification fails
    if not job or "error" in job:
        return "We could not verify your details. Please check your registration number and phone digits."

    # Retrieve verified job information
    status = status_text(job["status"])
    estimate = job_estimate(job["job_id"])

    ready_time = format_ready_time(
        estimate.get("estimated_ready_at")
    )

    # Prepare a safe fallback reply
    if ready_time:
        fallback = (
            f"{status.rstrip('.!?')}. "
            f"Estimated ready time: {ready_time}."
        )
    else:
        fallback = (
            f"{status.rstrip('.!?')}. "
            "Estimated ready time is currently unavailable."
        )

    # Generate a friendly AI reply
    try:
        reply = llm(
            f"Status: {status}\n"
            f"Estimated ready time: {ready_time or 'Unavailable'}",
            system=(
                "Write a friendly customer reply in at most "
                "two sentences. Use only the provided facts. "
                "Do not invent any information."
            )
        )

        if isinstance(reply, str) and reply.strip():
            cleaned = reply.strip()

            allowed_replies = {
                fallback,
                "Hello, " + fallback,
                "Hi, " + fallback
            }

            if cleaned in allowed_replies:
                return cleaned

    except Exception:
        pass

    return fallback