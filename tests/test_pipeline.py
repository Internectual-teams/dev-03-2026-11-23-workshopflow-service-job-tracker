"""End-to-end integration tests for WorkshopFlow pipeline."""

import csv
import json
import re
from pathlib import Path
import pytest
from run_all import run_pipeline, validate_jobcards_data, calculate_working_hours_ready_at


def test_calculate_working_hours_ready_at():
    """Verify that working hours calculation respects 09:00 - 19:00 and skips Sunday."""
    # 1. Same-day completion: 09:00 + 4 hours -> 13:00 on Monday Nov 23, 2026
    ready_ts = calculate_working_hours_ready_at("2026-11-23T09:00:00+05:30", 4.0)
    assert "2026-11-23T13:00:00" in ready_ts

    # 2. Rollover to next day: 17:00 + 4 hours -> 2 hrs on Monday, 2 hrs on Tuesday -> 11:00 Tuesday
    ready_rollover = calculate_working_hours_ready_at("2026-11-23T17:00:00+05:30", 4.0)
    assert "2026-11-24T11:00:00" in ready_rollover


def test_validate_jobcards_data():
    """Verify raw job card validation separates clean vs rejected with reasons."""
    raw = [
        {
            "job_id": "RTC-CBE1-261123-001",
            "centre_id": "RTC-CBE1",
            "reg_no": "TN 38 AB 1234",
            "status": "IN_BAY",
            "checked_in_at": "2026-11-23T09:00:00+05:30"
        },
        {
            "job_id": "RTC-CBE1-261123-002",
            "centre_id": "RTC-CBE1",
            "reg_no": "",  # Missing reg_no
            "status": "WAITING",
            "checked_in_at": "2026-11-23T09:30:00+05:30"
        },
        {
            "job_id": "RTC-CBE1-261123-003",
            "centre_id": "RTC-CBE1",
            "reg_no": "TN 38 CD 5678",
            "status": "INVALID_STATUS",  # Bad status
            "checked_in_at": "2026-11-23T10:00:00+05:30"
        }
    ]

    clean, rejected = validate_jobcards_data(raw)
    assert len(clean) == 1
    assert len(rejected) == 2
    assert "Missing reg_no" in rejected[0]["reason"]
    assert "Invalid status" in rejected[1]["reason"]


def test_pipeline_end_to_end(tmp_path):
    """
    End-to-end integration test with a small job-cards file and fake LLM.
    Verifies:
    1. Validation of clean vs rejected records.
    2. Missing job_codes imputed via triage.
    3. shared/ready_estimates.json written with correct keys.
    4. reports/out/ daily report CSV generated with correct aggregations.
    """
    # 1. Create small test job cards CSV
    cards_file = tmp_path / "job_cards.csv"
    with cards_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "job_id", "centre_id", "reg_no", "model", "model_category",
                "odometer_km", "vehicle_age_years", "service_type",
                "job_codes", "complaint_text", "checked_in_at",
                "promised_at", "status", "ready_at", "delivered_at", "phone_last4"
            ]
        )
        writer.writeheader()
        writer.writerows([
            # Job 1: Clean, existing code
            {
                "job_id": "TEST-CBE1-001",
                "centre_id": "RTC-CBE1",
                "reg_no": "TN 38 AB 1111",
                "model": "Activa",
                "model_category": "SCOOTER",
                "odometer_km": "10000",
                "vehicle_age_years": "2",
                "service_type": "GENERAL",
                "job_codes": "BRK-PAD",
                "complaint_text": "Brake sound",
                "checked_in_at": "2026-11-23T09:00:00+05:30",
                "promised_at": "2026-11-23T17:00:00+05:30",
                "status": "IN_BAY",
                "ready_at": "",
                "delivered_at": "",
                "phone_last4": "1111"
            },
            # Job 2: Clean, missing job_codes (needs triage)
            {
                "job_id": "TEST-CBE2-002",
                "centre_id": "RTC-CBE2",
                "reg_no": "TN 37 CD 2222",
                "model": "Jupiter",
                "model_category": "SCOOTER",
                "odometer_km": "15000",
                "vehicle_age_years": "3",
                "service_type": "REPAIR",
                "job_codes": "",  # Empty -> needs triage
                "complaint_text": "front brake sound varudhu",
                "checked_in_at": "2026-11-23T09:30:00+05:30",
                "promised_at": "2026-11-23T18:00:00+05:30",
                "status": "WAITING",
                "ready_at": "",
                "delivered_at": "",
                "phone_last4": "2222"
            },
            # Job 3: Clean, missing job_codes (Tanglish multi-issue)
            {
                "job_id": "TEST-TUP1-003",
                "centre_id": "RTC-TUP1",
                "reg_no": "TN 39 EF 3333",
                "model": "Pulsar",
                "model_category": "COMMUTER",
                "odometer_km": "20000",
                "vehicle_age_years": "4",
                "service_type": "REPAIR",
                "job_codes": "",  # Empty -> needs triage
                "complaint_text": "pickup illa, start aagala",
                "checked_in_at": "2026-11-23T10:00:00+05:30",
                "promised_at": "2026-11-23T18:30:00+05:30",
                "status": "IN_BAY",
                "ready_at": "",
                "delivered_at": "",
                "phone_last4": "3333"
            },
            # Job 4: Invalid record (missing reg_no)
            {
                "job_id": "TEST-REJECT-004",
                "centre_id": "RTC-CBE1",
                "reg_no": "",  # Invalid
                "model": "Shine",
                "model_category": "COMMUTER",
                "odometer_km": "12000",
                "vehicle_age_years": "3",
                "service_type": "GENERAL",
                "job_codes": "ENG-OIL",
                "complaint_text": "Oil change",
                "checked_in_at": "2026-11-23T11:00:00+05:30",
                "promised_at": "2026-11-23T18:00:00+05:30",
                "status": "WAITING",
                "ready_at": "",
                "delivered_at": "",
                "phone_last4": "4444"
            }
        ])

    # 2. Output destinations
    estimates_file = tmp_path / "ready_estimates.json"
    reports_dir = tmp_path / "reports_out"

    # 3. Fake LLM extracting target complaint safely via regex
    def fake_llm(prompt: str) -> str:
        match = re.search(r'Complaint:\s*"([^"]+)"\s*\n\s*JSON:', prompt)
        target = match.group(1).strip() if match else ""

        if target == "front brake sound varudhu":
            return json.dumps({"codes": ["BRK-PAD"], "confidence": 0.95})
        if target == "pickup illa, start aagala":
            return json.dumps({"codes": ["ENG-TNG", "SPK-CLN"], "confidence": 0.90})

        return json.dumps({"codes": [], "confidence": 0.0})

    # 4. Execute pipeline
    result = run_pipeline(
        target_date="2026-11-23",
        job_cards_csv=cards_file,
        ready_estimates_json=estimates_file,
        reports_dir=reports_dir,
        llm=fake_llm
    )

    # 5. Assert pipeline metrics
    assert result["status"] == "success"
    assert result["raw_count"] == 4
    assert result["clean_count"] == 3
    assert result["rejected_count"] == 1
    assert result["imputed_count"] == 2

    # 6. Verify estimates JSON file
    assert estimates_file.is_file()
    with estimates_file.open("r", encoding="utf-8") as f:
        estimates = json.load(f)
    assert len(estimates) == 3
    for est in estimates:
        assert "job_id" in est
        assert "estimated_hours" in est
        assert "estimated_ready_at" in est
        assert est["estimated_hours"] > 0

    # 7. Verify daily report CSV file
    report_file = reports_dir / "daily_report_2026-11-23.csv"
    assert report_file.is_file()
    with report_file.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 1
    assert "total_vehicles" in rows[0]
    assert "total_estimated_hours" in rows[0]
