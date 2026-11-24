# WorkshopFlow Service Job Tracker

**Team-Gamma** · Internectual Project Team · Sprint 2026-11-23 to 2026-11-29

## Client: Ranga Two-Wheeler Care

Ranga Two-Wheeler Care runs six multi-brand service centres in Coimbatore and Tiruppur and services about 180 scooters and motorcycles a day. Customers drop their vehicle in the morning and call three or four times to ask when it will be ready, because service advisors guess delivery times. Complaints are written on paper job cards in a mix of English and Tamil ('front brake sound varudhu', 'pickup illa'), so mechanics lose time working out what to check, and the owner has no daily view of how each centre is doing. The operations head wants WorkshopFlow: digital job cards with clean data, complaint text turned into standard job codes, an estimated ready time for every vehicle, short status replies customers can get without calling, and a daily report for the owner.

**Sprint goal:** Give every vehicle a clean digital job card, standard job codes and an estimated ready time, with short customer status replies and a daily report for the owner.

---

## Team Parts and Owners Table

| Member | Part / Module | Assigned Folder | Produces | Consumes |
|---|---|---|---|---|
| **Vignesh** *(Integration Owner)* | Complaint Triage & Pipeline Runner | `triage/`, `run_all.py` | `shared/job_codes.csv`, `shared/ready_estimates.json`, `reports/out/` | `shared/job_cards.csv` |
| **Suriya M** | Job-card Data & Validation Store | `jobcards/` | `shared/job_cards.csv` | `shared/job_codes.csv` |
| **Madhusri AT** | Ready-time Estimate Model | `ready_time/` | `shared/ready_estimates.json` | `shared/job_cards.csv`, `shared/job_codes.csv` |
| **Mahalakshmi Edupuganti** | Customer Status Assistant | `status_agent/` | Customer replies / Status tools | `shared/job_cards.csv`, `shared/ready_estimates.json` |
| **Saran** | Daily Workshop Report | `reports/` | Daily Summary in `reports/out/` | `shared/job_cards.csv`, `shared/ready_estimates.json` |

---

## Setup Steps

1. **Prerequisites:**
   * Python 3.10+ (tested on Python 3.14).
   * Pytest for automated unit and integration tests.

2. **Clone & Environment Setup:**
   ```bash
   git clone https://github.com/Internectual-teams/dev-03-2026-11-23-workshopflow-service-job-tracker.git
   cd dev-03-2026-11-23-workshopflow-service-job-tracker
   ```

3. **Verify Test Suites:**
   ```bash
   # Run triage unit tests
   pytest triage/test_triage.py -v

   # Run status agent tool tests
   pytest status_agent/test_tools.py -v

   # Run end-to-end pipeline integration tests
   pytest tests/test_pipeline.py -v
   ```

---

## One-Command Pipeline Run

Execute the full WorkshopFlow daily data pipeline with one command:

```bash
python run_all.py --date 2026-11-23
```

### Pipeline Execution Stages:
1. **Validation (`jobcards`)**: Ingests raw job cards from `shared/job_cards.csv`, validates mandatory fields and status values, separating clean vs rejected records.
2. **Triage Imputation (`triage`)**: Scans clean cards for missing `job_codes` and auto-populates them from `complaint_text` using few-shot AI / Tanglish keyword fallback.
3. **Ready-Time Estimates (`ready_time`)**: Computes duration in standard hours and projects completion timestamps respecting working hours (09:00–19:00 Mon–Sat), writing results to `shared/ready_estimates.json`.
4. **Daily Management Report (`reports`)**: Generates aggregated centre-wise and status-wise summaries saved directly to `reports/out/daily_report_<date>.csv`.

---

## Full Pipeline Run Demonstration

```text
======================================================================
WorkshopFlow Pipeline Execution - Date: 2026-11-23
======================================================================
[Stage 0] Ingested 10 raw job card records from job_cards.csv
[Stage 1] Validation: 10 clean, 0 rejected
[Stage 2] Triage Imputation: 4 job cards auto-assigned standard job codes
[Stage 3] Ready-Time Estimates: Wrote 10 predictions to ready_estimates.json
[Stage 4] Daily Report: Generated daily_report_2026-11-23.csv in reports/out
======================================================================
PIPELINE COMPLETED SUCCESSFULLY!
======================================================================
```

---

## Example: Customer Status Reply (`status_agent`)

Customers can check their vehicle status via WhatsApp/SMS without calling the workshop. The assistant verifies registration number and the last 4 digits of the registered phone number:

```python
from status_agent.tools import find_job, status_text, job_estimate

# Customer inquires: Reg No: "TN 38 AB 1234", Phone Last 4: "4321"
job = find_job("TN 38 AB 1234", "4321")
estimate = job_estimate(job["job_id"])

# Status message delivered to customer:
friendly_status = status_text(job["status"])
reply = f"{friendly_status} Estimated ready time: {estimate['estimated_ready_at']}."
print(reply)
# Output: "Your vehicle is currently being serviced. Estimated ready time: 2026-11-23T17:00:00+05:30."
```

---

## Integration Notes (Contract Mismatches Fixed)

As integration owner, the following contract discrepancies between individual parts were identified and resolved in `run_all.py`:

1. **Column Naming Discrepancy (`category` vs `model_category`):**
   * *Problem:* `status_agent/sample/job_cards.csv` used `category` (with a separate `model` column), whereas the `README.md` contract defined `model_category (SCOOTER / COMMUTER / PREMIUM)`.
   * *Fix:* The validation and ingestion layer aliases both `category` and `model_category` dynamically (`job["model_category"] = job.get("model_category") or job.get("category")`), ensuring zero data loss and cross-compatibility.

2. **Hardcoded Sample Paths vs Shared Contract Paths:**
   * *Problem:* `status_agent/tools.py` hardcoded paths to its local `sample/` directory.
   * *Fix:* Maintained fallback paths checking `shared/` first, and falling back to `<module>/sample/` so components remain isolated during development but operate seamlessly when integrated.

3. **Unassigned Job Codes on Intake:**
   * *Problem:* Raw intake job cards often have empty `job_codes` because service advisors do not have time to enter standard codes manually.
   * *Fix:* Integrated `triage.triage()` into Stage 2 to detect blank codes and impute standardized codes directly from bilingual Tamil/English complaint text.

4. **Working Hours & Sunday Boundary Handling:**
   * *Problem:* Standard addition of hours to `checked_in_at` does not respect workshop operational hours (09:00 to 19:00, Monday through Saturday).
   * *Fix:* Implemented `calculate_working_hours_ready_at()` enforcing 10-hour working days and automatic rollover past 19:00 and skipping Sundays.

---

## Repository Structure

```
workshopflow/
├── README.md                 # Project brief, run steps, parts table, integration notes
├── run_all.py                # Integration owner: one-command master pipeline
├── shared/                   # Shared files produced and consumed across parts
│   ├── job_codes.csv         # Master job codes (produced by triage)
│   ├── job_cards.csv         # Master job cards dataset
│   └── ready_estimates.json  # Ready-time predictions (produced by ready_time)
├── jobcards/     (Suriya)    # Job-card validation + job-card store
├── triage/       (Vignesh)   # Complaint text → standard job codes
│   ├── triage.py             # Few-shot AI triage + Tanglish keyword engine
│   ├── sample/               # Local sample files
│   └── tests/                # Complaints benchmark dataset & evaluation
├── ready_time/   (Madhusri)  # Ready-time estimate model
├── status_agent/ (Mahalakshmi) # Customer status replies & tools
├── reports/      (Saran)     # Owner's daily workshop report
│   └── out/                  # Output daily reports
└── tests/                    # End-to-end integration tests
    └── test_pipeline.py      # E2E pipeline regression tests
```
