
# WorkshopFlow Task 1 - Pytest Tests

from status_agent.tools import find_job, status_text


def test_correct_lookup():
    """Correct registration and phone digits."""
    result = find_job("TN 38 AB 1234", "4321")

    assert result["job_id"] == "RTC-CBE1-261123-001"
    assert result["status"] == "IN_BAY"


def test_wrong_phone_digits():
    """Wrong phone digits must not reveal job details."""
    result = find_job("TN 38 AB 1234", "9999")

    assert result == {"error": "not_verified"}


def test_unknown_registration():
    """Unknown vehicle returns the same error."""
    result = find_job("TN 00 ZZ 9999", "4321")

    assert result == {"error": "not_verified"}


def test_registration_normalization():
    """Registration lookup ignores spaces and case."""
    result = find_job("tn38ab1234", "4321")

    assert result["job_id"] == "RTC-CBE1-261123-001"


def test_all_status_messages():
    """All five statuses have friendly messages."""
    expected = {
        "WAITING": "Your vehicle is waiting for service.",
        "IN_BAY": "Your vehicle is currently being serviced.",
        "WASHING": "Your vehicle is being washed.",
        "READY": "Your vehicle is ready for pickup.",
        "DELIVERED": "Your vehicle has been delivered."
    }

    for status, message in expected.items():
        assert status_text(status) == message


def test_latest_job(tmp_path, monkeypatch):
    """Return the most recent job for a vehicle."""
    import csv
    import status_agent.tools as tools

    csv_file = tmp_path / "job_cards.csv"

    with csv_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "job_id", "reg_no", "phone_last4",
                "checked_in_at", "status", "ready_at"
            ]
        )
        writer.writeheader()
        writer.writerows([
            {
                "job_id": "OLD-001",
                "reg_no": "TN 38 AB 1234",
                "phone_last4": "4321",
                "checked_in_at": "2026-11-20T09:00:00+05:30",
                "status": "DELIVERED",
                "ready_at": ""
            },
            {
                "job_id": "NEW-002",
                "reg_no": "TN 38 AB 1234",
                "phone_last4": "4321",
                "checked_in_at": "2026-11-23T09:00:00+05:30",
                "status": "IN_BAY",
                "ready_at": ""
            }
        ])

    monkeypatch.setattr(tools, "CSV_PATH", csv_file)

    result = tools.find_job("tn38ab1234", "4321")

    assert result["job_id"] == "NEW-002"
from status_agent.tools import job_estimate

def test_job_estimate():
    result = job_estimate("RTC-CBE1-261123-001")

    assert result["job_id"] == "RTC-CBE1-261123-001"
    assert result["estimated_hours"] == 3.5
    assert result["estimated_ready_at"] == "2026-11-23T17:00:00+05:30"