"""Loads employees (CSV), leave (JSON) and policies (Markdown) into one SQL database."""

import json
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine, text

from hrassist.settings import DATA, POLICIES, engine

DEPARTMENT_NAMES = {"tech": "Technology", "ops": "Operations", "hr": "Human Resources"}


def clean_employees(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.rename(columns={
        "Employee ID": "employee_id", "Department": "department", "Hire Date": "hired_on", "Status": "status",
    })
    department = frame["department"].str.strip().str.lower()
    frame["department"] = department.map(DEPARTMENT_NAMES).fillna(department.str.title())
    iso = pd.to_datetime(frame["hired_on"], format="%Y-%m-%d", errors="coerce")
    day_first = pd.to_datetime(frame["hired_on"], format="%d/%m/%Y", errors="coerce")
    frame["hired_on"] = iso.fillna(day_first).dt.date
    return frame.dropna(subset=["employee_id", "hired_on"]).drop_duplicates("employee_id")


def clean_leave(raw: list[dict], employees: pd.DataFrame) -> pd.DataFrame:
    frame = pd.DataFrame(raw).rename(columns={"employee": "employee_id", "type": "leave_type", "start": "starts_on"})
    frame["starts_on"] = pd.to_datetime(frame["starts_on"]).dt.date
    frame = frame[frame["days"].gt(0) & frame["employee_id"].isin(employees["employee_id"])]
    return frame.astype({"days": int})


def read_policies(folder: Path = POLICIES) -> pd.DataFrame:
    """Turns unstructured Markdown into one row for each section."""
    rows = []
    for path in sorted(folder.glob("*.md")):
        title, *sections = path.read_text(encoding="utf-8").split("\n## ")
        for section in sections:
            heading, body = section.split("\n", 1)
            rows.append({
                "source": f"{title.removeprefix('# ').strip()} / {heading.strip()}", "body": body.strip(),
            })
    return pd.DataFrame(rows)


def run(database: Engine = engine) -> dict[str, dict[str, int]]:
    raw_employees = pd.read_csv(DATA / "employees.csv")
    raw_leave = json.loads((DATA / "leave.json").read_text())
    employees = clean_employees(raw_employees)
    leave = clean_leave(raw_leave, employees)
    policies = read_policies()

    with database.begin() as connection:
        employees.to_sql("employees", connection, index=False, if_exists="replace")
        leave.to_sql("leave_taken", connection, index=False, if_exists="replace")
        policies.to_sql("policy_sections", connection, index=False, if_exists="replace")
        # ELT step: this summary is built by the database from the loaded tables.
        connection.execute(text("DROP TABLE IF EXISTS department_summary"))
        connection.execute(text("""
            CREATE TABLE department_summary AS
            SELECT e.department,
                   COUNT(*) AS employees,
                   SUM(COALESCE(l.vacation, 0)) AS vacation_days,
                   SUM(COALESCE(l.sick, 0)) AS sick_days
            FROM employees e
            LEFT JOIN (
                SELECT employee_id,
                       SUM(CASE WHEN leave_type = 'vacation' THEN days ELSE 0 END) AS vacation,
                       SUM(CASE WHEN leave_type = 'sick' THEN days ELSE 0 END) AS sick
                FROM leave_taken GROUP BY employee_id
            ) l ON l.employee_id = e.employee_id
            GROUP BY e.department
        """))
    return {
        "employees": {"read": len(raw_employees), "kept": len(employees)},
        "leave": {"read": len(raw_leave), "kept": len(leave)},
        "policy sections": {"read": len(policies), "kept": len(policies)},
    }


if __name__ == "__main__":
    for name, counts in run().items():
        print(f"{name}: read {counts['read']}, kept {counts['kept']}")
