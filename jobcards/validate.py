
import re
from datetime import datetime
def normalise_reg(t):
    s = re.sub(r'[^A-Za-z0-9]','',t).upper()
    m = re.fullmatch(r'([A-Z]{2})(\d{2})([A-Z]{1,2})(\d{4})',s)
    return " ".join(m.groups()) if m else None

def validate_jobcards(raw):
    valid_rows = []
    rejected_rows = []
    
    for row in raw:
        reasons = []
        flag = True
        reg_no = row["reg_no"]
        returned_row = normalise_reg(reg_no)
        centre_id = row["centre_id"]
        row["status"] = row["status"].replace(" ","_").strip().upper()
        try:
            odometer = int(row["odometer_km"].replace(",","").strip())
            row["odometer_km"] = odometer
        except ValueError:
            flag = False
            reasons.append("Invalid odometer value")
        try:
            checked_in = datetime.fromisoformat(row["checked_in_at"])
            promised_at = datetime.fromisoformat(row["promised_at"])
            
            if checked_in > promised_at:
            flag = False
            reasons.append("Promised time is earlier than checked-in time")
        except ValueError:
            flag = False
            reasons.append("Invalid timestamp format")
        if returned_row is None:
            flag = False
            reasons.append("Invalid registration number")
        if centre_id not in ["RTC-CBE1","RTC-CBE2","RTC-CBE3","RTC-TUP1","RTC-TUP2","RTC-TUP3"]:
            flag = False
            reasons.append("Invalid center ID")
        if not row["job_id"].startswith(centre_id):
            flag = False
            reasons.append("Invalid job ID")
        if row["model_category"] not in ["SCOOTER","COMMUTER","PREMIUM"]:
            flag =False
            reasons.append("Invalid model category")
        if not row["vehicle_age_years"].isdigit():
            flag = False
            reasons.append("Invalid vehicle age years")
        if row["service_type"] not in  ["GENERAL","ACCIDENT","REPAIR"]:
            flag = False
            reasons.append("Invalid service type")
        if not row["complaint_text"].strip():
            flag = False
            reasons.append("Empty on complain field")
        if row["status"] not in ["IN_BAY","WAITING","WASHING","READY","DELIVERED"]:
            flag = False
            reasons.append("Invalid status")
        if flag:
            valid_rows.append(row)
        else:
            reason = "; ".join(reasons)
            row["reason"] = reason
            rejected_rows.append(row)
    
    return valid_rows, rejected_rows 