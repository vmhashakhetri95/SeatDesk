
import sqlite3
import re
from pathlib import Path

# Connect to the SeatDesk database
connection = sqlite3.connect("seatdesk.db")
cursor = connection.cursor()

# Read SQL reports
sql_file = Path("sql/reports.sql")
sql_content = sql_file.read_text(encoding="utf-8")

# Remove full-line SQL comments
sql_content = re.sub(
    r"(?m)^\s*--.*$",
    "",
    sql_content
)

# Split into individual SQL queries
queries = [
    query.strip()
    for query in sql_content.split(";")
    if query.strip()
]

# Execute each report
for number, query in enumerate(queries, start=1):
    print(f"\n{'=' * 45}")
    print(f"REPORT R{number}")
    print("=" * 45)

    try:
        cursor.execute(query)

        rows = cursor.fetchall()

        if rows:
            columns = [
                description[0]
                for description in cursor.description
            ]

            print(" | ".join(columns))

            for row in rows:
                print(" | ".join(str(value) for value in row))
        else:
            print("No records found.")

    except sqlite3.Error as error:
        print(f"SQL ERROR in R{number}: {error}")

connection.close()
