from datetime import datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.schema import initialize_database
from app.models.result import Result


def test_upgrade_legacy_results_preserves_records_and_publication():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE results (id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, "
            "total_marks INTEGER, percentage FLOAT, grade VARCHAR)"
        )
        connection.exec_driver_sql(
            "INSERT INTO results VALUES (1, 7, 82, 82.0, 'A')"
        )

    initialize_database(engine)

    published_at = datetime(2026, 9, 14, 12)
    with Session(engine) as db:
        result = db.execute(select(Result)).scalar_one()
        assert (result.student_id, result.total_marks, result.percentage, result.grade) == (7, 82, 82.0, "A")
        assert result.is_published is False
        assert result.published_at is None
        result.is_published = True
        result.published_at = published_at
        db.commit()

    initialize_database(engine)

    with Session(engine) as db:
        result = db.execute(select(Result)).scalar_one()
        assert result.is_published is True
        assert result.published_at == published_at
