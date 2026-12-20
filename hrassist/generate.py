"""Creates invented HR exports. They are untidy on purpose, the way real exports are."""

import json
import random
from datetime import date, timedelta

import pandas as pd

from hrassist.settings import DATA

DEPARTMENTS = {
    "Technology": ["Technology", "technology ", "Tech"],
    "Operations": ["Operations", "OPERATIONS", "Ops"],
    "Finance": ["Finance", "finance", "Finance "],
    "Human Resources": ["Human Resources", "HR", "human resources"],
    "Legal": ["Legal"],
}


def generate(people: int = 300, seed: int = 11) -> tuple[pd.DataFrame, list[dict]]:
    rng = random.Random(seed)
    employees, leave = [], []
    for number in range(1, people + 1):
        # Legal has 3 people, so reports can be tested for hiding very small groups.
        department = "Legal" if number <= 3 else rng.choice(list(DEPARTMENTS)[:4])
        hired = date(2015, 1, 1) + timedelta(days=rng.randrange(4000))
        employees.append({
            "Employee ID": f"E{number:04}",
            "Department": rng.choice(DEPARTMENTS[department]),
            "Hire Date": hired.strftime(rng.choice(["%Y-%m-%d", "%d/%m/%Y"])),
            "Status": rng.choice(["Full-time", "Full-time", "Full-time", "Part-time"]),
        })
        for _ in range(rng.randrange(5)):
            days = rng.choice([1, 1, 2, 3, 5])
            leave.append({
                "employee": f"E{number:04}",
                "type": rng.choice(["vacation", "sick"]),
                "start": str(date(2026, 1, 1) + timedelta(days=rng.randrange(330))),
                "days": days if rng.random() > 0.02 else None,
            })
    employees += rng.sample(employees, 6)  # repeated rows
    leave.append({"employee": "E9999", "type": "sick", "start": "2026-05-04", "days": 2})  # unknown person
    return pd.DataFrame(employees), leave


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    staff, absences = generate()
    staff.to_csv(DATA / "employees.csv", index=False)
    (DATA / "leave.json").write_text(json.dumps(absences))
    print(f"Wrote {len(staff)} employee rows and {len(absences)} leave records")
