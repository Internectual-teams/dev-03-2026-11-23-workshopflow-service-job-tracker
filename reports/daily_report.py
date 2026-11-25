
import pandas as pd
import argparse
from pathlib import Path
from datetime import date


def daily_summary(job_cards: pd.DataFrame, day: date) -> pd.DataFrame:


    centres = [
        "RTC-CBE1",
        "RTC-CBE2",
        "RTC-CBE3",
        "RTC-TUP1",
        "RTC-TUP2",
        "RTC-TUP3"
    ]

    jobs = job_cards.copy()

    required_columns = [
        "centre_id",
        "checked_in_at",
        "promised_at",
        "ready_at",
        "delivered_at"
    ]


    missing_columns = [
        col for col in required_columns if col not in jobs.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )


    time_columns = [
        "checked_in_at",
        "promised_at",
        "ready_at",
        "delivered_at"
    ]

    for column in time_columns:
        jobs[column] = pd.to_datetime(
            jobs[column],
            errors="coerce"
        )

    selected_day = pd.Timestamp(day).date()

    jobs["checkin_date"] = jobs["checked_in_at"].dt.date
    jobs["delivery_date"] = jobs["delivered_at"].dt.date

    checked = jobs[
        jobs["checkin_date"] == selected_day
    ].copy()

    delivered = jobs[
        jobs["delivery_date"] == selected_day
    ].copy()

    open_jobs = jobs[
        (jobs["checkin_date"] <= selected_day) &
        (
            jobs["delivered_at"].isna() |
            (jobs["delivery_date"] > selected_day)
        )
    ].copy()

    delivered["turnaround_hours"] = (
        delivered["delivered_at"] -
        delivered["checked_in_at"]
    ).dt.total_seconds() / 3600

    delivered["is_late"] = (
        delivered["ready_at"] > delivered["promised_at"]
    )

    checked_count = (
        checked.groupby("centre_id").size()
    )

    delivered_count = (
        delivered.groupby("centre_id").size()
    )

    open_count = (
        open_jobs.groupby("centre_id").size()
    )

    avg_hours = (
        delivered.groupby("centre_id")[
            "turnaround_hours"
        ].mean()
    )

    valid_late = delivered.dropna(
        subset=["ready_at", "promised_at"]
    )

    late_percentage = (
        valid_late.groupby("centre_id")["is_late"].mean() * 100
    )

    report = pd.DataFrame({
        "checked_in": checked_count.reindex(
            centres, fill_value=0
        ),

        "delivered": delivered_count.reindex(
            centres, fill_value=0
        ),

        "open": open_count.reindex(
            centres, fill_value=0
        ),

        "avg_turnaround_hours": avg_hours.reindex(
            centres
        ).round(1).fillna(0),

        "late_pct": late_percentage.reindex(
            centres
        ).round(1).fillna(0)
    })

    report.index.name = "centre_id"

    return report.reset_index()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Daily Workshop Report"
    )

    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=date(2026, 11, 24),
        help="Report date in YYYY-MM-DD format"
    )

    args = parser.parse_args()

    current_folder = Path(__file__).resolve().parent

    sample_path = (
        current_folder /
        "sample" /
        "job_cards_sample.csv"
    )

    if not sample_path.exists():
        raise FileNotFoundError(
            f"Sample CSV file not found: {sample_path}"
        )

    df = pd.read_csv(sample_path)

    result = daily_summary(df, args.date)

    print("\n========== DAILY WORKSHOP REPORT ==========")
    print(f"Report Date: {args.date}")
    print("-------------------------------------------")

    print(result.to_string(index=False))

    print("-------------------------------------------")
    print("Daily report generated successfully!")
    print("===========================================\n")
