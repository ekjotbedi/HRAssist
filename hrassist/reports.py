"""Totals for HR. Nothing here can return a row about one person."""

from sqlalchemy import text

from hrassist.settings import engine

SMALLEST_GROUP = 5  # smaller groups could reveal who took leave


def department_report() -> list[dict]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("""
                SELECT department, employees,
                       ROUND(vacation_days * 1.0 / employees, 1) AS vacation_days_each,
                       ROUND(sick_days * 1.0 / employees, 1) AS sick_days_each
                FROM department_summary
                WHERE employees >= :smallest
                ORDER BY employees DESC, department
            """),
            {"smallest": SMALLEST_GROUP},
        )
        # MySQL returns decimals, which JSON cannot hold.
        return [{k: v if isinstance(v, (str, int)) else float(v) for k, v in row.items()} for row in rows.mappings()]
