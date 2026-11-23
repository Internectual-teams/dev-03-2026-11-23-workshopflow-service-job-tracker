
# WorkshopFlow - Task 1
# Status Lookup Tools with Customer Verification

import csv
import json
from pathlib import Path

# Location of sample CSV file
SAMPLE_DIR = Path(__file__).resolve().parent / "sample"
CSV_PATH = SAMPLE_DIR / "job_cards.csv"

NOT_VERIFIED = {"error": "not_verified"}


def normalize_reg_no(reg_no):
    """Remove spaces and normalize registration number."""
    return "".join(reg_no.upper().split())


def find_job(reg_no, phone_last4):
    """
    Find the latest vehicle job using registration number
    and the last four digits of the registered phone number.
    """

    # Validate registration number
    if not isinstance(reg_no, str):
        return NOT_VERIFIED.copy()

    # Validate phone digits
    if not isinstance(phone_last4, str):
        return NOT_VERIFIED.copy()

    if (
        len(phone_last4) != 4
        or not phone_last4.isascii()
        or not phone_last4.isdigit()
    ):
        return NOT_VERIFIED.copy()

    normalized_reg = normalize_reg_no(reg_no)

    if not normalized_reg:
        return NOT_VERIFIED.copy()

    # Read job cards from CSV
    try:
        with CSV_PATH.open(
            "r", newline="", encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            jobs = [
                job for job in reader
                if normalize_reg_no(
                    job.get("reg_no") or ""
                ) == normalized_reg
            ]

    except (OSError, UnicodeError, csv.Error):
        return NOT_VERIFIED.copy()

    # No matching registration
    if not jobs:
        return NOT_VERIFIED.copy()

    # Find the latest job
    latest_job = max(
        jobs,
        key=lambda job: job.get("checked_in_at") or ""
    )

    # Verify phone digits
    if latest_job.get("phone_last4") != phone_last4:
        return NOT_VERIFIED.copy()

    # Return limited job details
    return {
        "job_id": latest_job["job_id"],
        "status": latest_job["status"],
        "ready_at": latest_job.get("ready_at", "")
    }


def status_text(status):
    """Convert job status into a customer-friendly message."""

    messages = {
        "WAITING": "Your vehicle is waiting for service.",
        "IN_BAY": "Your vehicle is currently being serviced.",
        "WASHING": "Your vehicle is being washed.",
        "READY": "Your vehicle is ready for pickup.",
        "DELIVERED": "Your vehicle has been delivered."
    }

    return messages.get(
        status,
        "Your vehicle status is currently unavailable."
    )

def job_estimate(job_id):
    """
    Retrieve the estimated ready time for a job.
    """

    json_path = SAMPLE_DIR / "ready_estimates.json"

    try:
        with json_path.open("r", encoding="utf-8") as file:
            estimates = json.load(file)

        for estimate in estimates:
            if estimate.get("job_id") == job_id:
                return {
                    "job_id": estimate["job_id"],
                    "estimated_hours": estimate["estimated_hours"],
                    "estimated_ready_at": estimate["estimated_ready_at"]
                }

    except (OSError, json.JSONDecodeError):
        return {"error": "estimate_unavailable"}

    return {"error": "estimate_unavailable"}


# Test the functions
if __name__ == "__main__":

    print("Test 1: Correct customer")
    print(find_job("TN 38 AB 1234", "4321"))

    print("\nTest 2: Wrong phone digits")
    print(find_job("TN 38 AB 1234", "9999"))

    print("\nTest 3: Unknown registration")
    print(find_job("TN 00 ZZ 9999", "4321"))

    print("\nTest 4: Different registration format")
    print(find_job("tn38ab1234", "4321"))

    print("\nTest 5: Customer-friendly status messages")

    for status in [
        "WAITING",
        "IN_BAY",
        "WASHING",
        "READY",
        "DELIVERED"
    ]:
        print(status, ":", status_text(status))

from status_agent.tools import job_estimate


def test_job_estimate():
    result = job_estimate("RTC-CBE1-261123-001")

    assert result["job_id"] == "RTC-CBE1-261123-001"
    assert result["estimated_hours"] == 3.5
    assert result["estimated_ready_at"] == "2026-11-23T17:00:00+05:30"