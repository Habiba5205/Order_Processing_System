
import re
from pathlib import Path

import pytest
from django.db import connection


@pytest.fixture(scope="session", autouse=True)
def create_unmanaged_test_tables(django_db_setup, django_db_blocker):
    schema_path = Path(__file__).parent / "sql" / "bookstore.sql"
    schema = schema_path.read_text(encoding="utf-8")

    with django_db_blocker.unblock():
        with connection.cursor() as cursor:
            statements = schema.split(";")

            for statement in statements:
                statement = statement.strip()

                if not statement:
                    continue

                # Users is already created by the accounts migration.
                if re.match(r"(?i)^CREATE\s+TABLE\s+Users\b", statement):
                    continue

                # Create only tables that do not already exist.
                statement = re.sub(
                    r"(?i)^CREATE\s+TABLE\s+",
                    "CREATE TABLE IF NOT EXISTS ",
                    statement,
                    count=1,
                )

                cursor.execute(statement)
