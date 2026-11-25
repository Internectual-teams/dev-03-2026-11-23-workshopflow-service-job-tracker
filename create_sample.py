
import csv
import os


columns = [
    "job_id",
    "centre_id",
    "reg_no",
    "model_category",
    "odometer_km",
    "vehicle_age_years",
    "service_type",
    "job_codes",
    "complaint_text",
    "checked_in_at",
    "promised_at",
    "status",
    "ready_at",
    "delivered_at",
    "phone_last4"
]

centres = [
    "RTC-CBE1",
    "RTC-CBE2",
    "RTC-CBE3",
    "RTC-TUP1",
    "RTC-TUP2",
    "RTC-TUP3"
]


registrations = [
    "TN 38 AB 1234",
    "tn38cd5678",
    "TN-38-EF-9012",
    "TN 39 GH 4567",
    "tn 40 jk 7890"
]

statuses = [
    "WAITING",
    "waiting",
    "in bay",
    "IN_BAY",
    "Washing",
    "READY",
    "delivered"
]

models = ["SCOOTER", "COMMUTER", "PREMIUM"]
services = ["GENERAL", "REPAIR", "ACCIDENT"]

complaints = [
    "Engine noise",
    "Brake issue",
    "Oil replacement",
    "Battery problem",
    "General service",
    "Clutch issue"
]

rows = []

for i in range(40):
    centre = centres[i % len(centres)]

    row = {
        "job_id": f"{centre}-261123-{i + 1:03}",
        "centre_id": centre,
        "reg_no": registrations[i % len(registrations)],
        "model_category": models[i % len(models)],
        "odometer_km": str(8500 + i * 250),
        "vehicle_age_years": (i % 10) + 1,
        "service_type": services[i % len(services)],
        "job_codes": "BRK-ADJ;ENG-OIL",
        "complaint_text": complaints[i % len(complaints)],
        "checked_in_at": f"2026-11-23T09:{i % 60:02}:00+05:30",
        "promised_at": f"2026-11-23T15:{i % 60:02}:00+05:30",
        "status": statuses[i % len(statuses)],
        "ready_at": "",
        "delivered_at": "",
        "phone_last4": f"{4500 + i}"
    }

    rows.append(row)

os.makedirs("jobcards/raw", exist_ok=True)

file_path = "jobcards/raw/jobcards_export.csv"

with open(file_path, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print(f"Created {len(rows)} job-card records successfully!")
print(f"File saved at: {file_path}")
