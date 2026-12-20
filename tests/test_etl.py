import pandas as pd
from sqlalchemy import text

from hrassist.etl import clean_employees, clean_leave, read_policies
from hrassist.reports import department_report
from hrassist.settings import engine


def raw(*rows):
    return pd.DataFrame(rows, columns=["Employee ID", "Department", "Hire Date", "Status"])


def test_department_names_and_both_date_formats_are_fixed():
    result = clean_employees(raw(
        ["E1", "Tech", "2024-03-05", "Full-time"], ["E2", " HR ", "05/03/2024", "Part-time"],
        ["E3", "OPERATIONS", "2024-03-05", "Full-time"],
    ))
    assert list(result["department"]) == ["Technology", "Human Resources", "Operations"]
    assert {str(day) for day in result["hired_on"]} == {"2024-03-05"}


def test_repeats_and_unreadable_dates_are_dropped():
    result = clean_employees(raw(
        ["E1", "Legal", "2024-03-05", "Full-time"], ["E1", "Legal", "2024-03-05", "Full-time"],
        ["E2", "Legal", "soon", "Full-time"],
    ))
    assert list(result["employee_id"]) == ["E1"]


def test_leave_needs_a_known_person_and_a_length():
    people = pd.DataFrame({"employee_id": ["E1"]})
    rows = [{"employee": who, "type": "sick", "start": "2026-01-05", "days": days}
            for who, days in [("E1", 2), ("E1", None), ("E9", 1)]]
    assert list(clean_leave(rows, people)["days"]) == [2]


def test_each_policy_section_becomes_one_row():
    policies = read_policies()
    assert policies["source"].is_unique
    assert "Expenses / Mileage" in set(policies["source"])
    assert not policies["body"].str.contains("##").any()


def test_database_summary_matches_the_loaded_rows():
    with engine.connect() as connection:
        people = connection.execute(text("SELECT COUNT(*) FROM employees")).scalar()
        days = connection.execute(text("SELECT SUM(days) FROM leave_taken")).scalar()
        summary = connection.execute(
            text("SELECT SUM(employees), SUM(vacation_days + sick_days) FROM department_summary")
        ).one()
    assert (int(summary[0]), int(summary[1])) == (people, int(days))


def test_report_hides_very_small_departments():
    names = {row["department"] for row in department_report()}
    assert "Finance" in names
    assert "Legal" not in names
