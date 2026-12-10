from sqlalchemy import inspect
from sqlalchemy.engine import Connection, Engine

from app.db.base import Base
from app.db.session import engine


def _upgrade_result_publication(connection: Connection) -> None:
    columns = {column["name"] for column in inspect(connection).get_columns("results")}
    if_missing = "IF NOT EXISTS " if connection.dialect.name == "postgresql" else ""
    if "is_published" not in columns:
        connection.exec_driver_sql(
            f"ALTER TABLE results ADD COLUMN {if_missing}is_published BOOLEAN NOT NULL DEFAULT FALSE"
        )
    if "published_at" not in columns:
        connection.exec_driver_sql(
            f"ALTER TABLE results ADD COLUMN {if_missing}published_at TIMESTAMP"
        )


def initialize_database(database: Engine = engine) -> None:
    with database.begin() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        Base.metadata.create_all(bind=connection)
        _upgrade_result_publication(connection)
