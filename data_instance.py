import xml.etree.ElementTree as ET
from datetime import datetime
import os

def load_instance(file_path):
    """Parses .ros XML file, extracting hard/soft constraints."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Arquivo nao encontrado: {file_path}")

    tree = ET.parse(file_path)
    root = tree.getroot()

    # Helper to strip namespaces
    def clean_tag(tag):
        return tag.split('}')[-1]

    data = {
        "employees": [],
        "shift_types": [],
        "days_count": 0,
        "cover_requirements": {}, # {day: {shift: min_qty}}
        "shift_off_requests": [], 
        "shift_on_requests": []
    }

    # 1. Basic Data Extraction
    start_date, end_date = None, None
    
    for elem in root.iter():
        tag = clean_tag(elem.tag)
        
        if tag == "StartDate":
            start_date = datetime.strptime(elem.text, "%Y-%m-%d")
        elif tag == "EndDate":
            end_date = datetime.strptime(elem.text, "%Y-%m-%d")
        elif tag == "Employee":
            eid = elem.get("ID")
            if eid and eid not in data["employees"]:
                data["employees"].append(eid)
        elif tag == "Shift":
            sid = elem.get("ID")
            if sid and sid not in data["shift_types"]:
                data["shift_types"].append(sid)

    # Calculate duration
    if start_date and end_date:
        data["days_count"] = (end_date - start_date).days + 1
    else:
        data["days_count"] = 14 # Fallback

    # 2. Extract Constraints (Hard & Soft)
    for elem in root.iter():
        tag = clean_tag(elem.tag)
        
        # Hard: Daily Cover Requirements
        if tag == "DateSpecificCover":
            day_idx = None
            for child in elem:
                if clean_tag(child.tag) == "Day": day_idx = int(child.text)
            
            if day_idx is not None:
                data["cover_requirements"][day_idx] = {}
                for cover in elem:
                    if clean_tag(cover.tag) == "Cover":
                        s, m = None, 0
                        for info in cover:
                            if clean_tag(info.tag) == "Shift": s = info.text
                            if clean_tag(info.tag) == "Min": m = int(info.text)
                        if s: data["cover_requirements"][day_idx][s] = m

        # Soft: Shift Requests
        elif tag in ["ShiftOff", "ShiftOn"]:
            emp, day, shift, w = None, None, None, int(elem.get("weight", 1))
            for child in elem:
                ct = clean_tag(child.tag)
                if ct == "EmployeeID": emp = child.text
                if ct == "Day": day = int(child.text)
                if ct == "Shift": shift = child.text
            
            req_obj = {"employee": emp, "day": day, "shift": shift, "weight": w}
            
            if tag == "ShiftOff":
                data["shift_off_requests"].append(req_obj)
            else:
                data["shift_on_requests"].append(req_obj)

    return data