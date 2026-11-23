# WorkshopFlow Service Job Tracker

**Team-Gamma** · Internectual Project Team · Sprint 2026-11-23 to 2026-11-29

## Client: Ranga Two-Wheeler Care

Ranga Two-Wheeler Care runs six multi-brand service centres in Coimbatore and Tiruppur and services about 180 scooters and motorcycles a day. Customers drop their vehicle in the morning and call three or four times to ask when it will be ready, because service advisors guess delivery times. Complaints are written on paper job cards in a mix of English and Tamil ('front brake sound varudhu', 'pickup illa'), so mechanics lose time working out what to check, and the owner has no daily view of how each centre is doing. The operations head wants WorkshopFlow: digital job cards with clean data, complaint text turned into standard job codes, an estimated ready time for every vehicle, short status replies customers can get without calling, and a daily report for the owner.

**Sprint goal:** Give every vehicle a clean digital job card, standard job codes and an estimated ready time, with short customer status replies and a daily report for the owner.

## Team and parts

- **Madhusri AT **: Ready-time Estimate Model (AI & ML)

- **Mahalakshmi Edupuganti**: Customer Status Assistant (Agentic AI)

- **Saran**: Daily Workshop Report (Python)

- **Suriya M**: Job-card Data & Store (Python)

- **vignesh**: Complaint Triage (Agentic AI, integration owner) (integration owner this week)

## Contract between the parts

## Repository structure

```
workshopflow/
├── README.md
├── run_all.py                # integration owner: runs every part in order
├── shared/                   # files one part produces and other parts read
├── jobcards/     (Suriya)    # job-card validation + job-card store
├── triage/       (Vignesh)   # complaint text → job codes
├── ready_time/   (Madhusri)  # ready-time estimate model
├── status_agent/ (Mahalakshmi) # customer status replies
└── reports/      (Saran)     # owner's daily workshop report
```

Every part keeps its own sample copies of the shared files in `<part>/sample/` so nobody waits for a teammate. When the owner's shared file is merged, switch the path (keep it configurable).

## Shared files (who owns what, and when it is ready)

| File | Produced by | Used by | Ready by | Columns / fields |
|---|---|---|---|---|
| `shared/job_codes.csv` | triage (Vignesh) | jobcards, ready_time, reports | Day 2 | code, name, category (BRAKES / ENGINE / ELECTRICAL / TRANSMISSION / BODY / GENERAL), std_hours |
| `shared/job_cards.csv` | jobcards (Suriya) | triage, ready_time, status_agent, reports | Day 2 | job_id, centre_id, reg_no, model_category (SCOOTER / COMMUTER / PREMIUM), odometer_km, vehicle_age_years, service_type (GENERAL / REPAIR / ACCIDENT), job_codes (codes separated by ;), complaint_text, checked_in_at, promised_at, status (WAITING / IN_BAY / WASHING / READY / DELIVERED), ready_at, delivered_at, phone_last4 |
| `shared/ready_estimates.json` | ready_time (Madhusri) | status_agent, reports | Day 4 | list of {job_id, estimated_hours, estimated_ready_at} |

IDs and formats: centre_id `RTC-CBE1`, `RTC-CBE2`, `RTC-CBE3`, `RTC-TUP1`, `RTC-TUP2`, `RTC-TUP3`; job_id `<centre_id>-<YYMMDD>-<3 digits>` (for example `RTC-CBE2-261123-014`); reg_no normalised as `TN 38 AB 1234`; timestamps ISO 8601 in IST; working hours 9:00 to 19:00, Monday to Saturday.

## Interfaces

- `jobcards/validate.py`: `validate_jobcards(raw: DataFrame) -> tuple[DataFrame, DataFrame]` (clean, rejected with `reason`).
- `jobcards/store.py`: `JobCardStore(db_path)` with `add_job(dict)`, `move_status(job_id, new_status, at)`, `get(job_id)`, `find_by_reg(reg_no)`, `export_csv(path)`.
- `triage/triage.py`: `triage(complaint_text: str, llm=ask) -> dict` returning `{"codes": [...], "confidence": 0-1, "method": "ai" | "keywords"}`; codes always exist in `shared/job_codes.csv`.
- `ready_time/estimate.py`: `estimate_hours(job: dict) -> float` and `ready_at(checked_in_at, hours) -> datetime` (respects working hours).
- `status_agent/tools.py`: `find_job(reg_no, phone_last4)`, `job_estimate(job_id)`; `status_agent/agent.py`: `handle_message(text, phone_last4=None, llm=ask) -> str`.
- `reports/daily_report.py`: `daily_summary(job_cards: DataFrame, day: date) -> DataFrame`; CLI `python reports/daily_report.py --date YYYY-MM-DD`.

## Running the whole product

`python run_all.py --date YYYY-MM-DD` validates job cards → fills missing job codes with triage → writes ready estimates → writes the daily report to `reports/out/`. The workspace runs Python in the browser, so nothing here starts a web server or calls a teammate's running service: parts talk only through the shared files and the functions above, and AI calls are replaced by a fake function in tests.

## How we work

1. Create a branch named after your ticket key (for example `aiml-07-w5-02`). Never push directly to `main`.

2. Build your ticket in your part's folder. Commit often with clear messages.

3. Open a pull request into `main` and submit the PR link on your ticket in the Internectual workspace.

4. Review one teammate's pull request every week (comment and approve).

5. The integration owner merges approved pull requests, makes everything run together, updates this README with run steps and the live demo link.



_This repository is private during the sprint and becomes public afterwards so you can show it in your portfolio._