"""PY-0003-W1-01: Job-card export, validation and clean shared file"""
from jobcards.validate import validate_jobcards
import csv
def main():
    file_path = "jobcards/raw/jobcards_export.csv"
    with open(file_path,"r",newline="",encoding="utf-8") as file:
        raw = csv.DictReader(file)
        valid_rows, rejected_rows = validate_jobcards(raw)
    with open ("jobcards/output/rejected_rows.csv","w",newline="",encoding="UTF-8") as file:
        columns = list(rejected_rows[0].keys()) if rejected_rows else []
        writer = csv.DictWriter(file,fieldnames = columns)
        writer.writeheader()
        writer.writerows(rejected_rows)
    with open ("shared/job_cards.csv","w",newline="",encoding="UTF-8") as file:
        columns = list(valid_rows[0].keys()) if valid_rows else []
        writer = csv.DictWriter(file,fieldnames = columns)
        writer.writeheader()
        writer.writerows(valid_rows)
if __name__ == "__main__":
    main()
