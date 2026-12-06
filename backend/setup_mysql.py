"""Provision the local MySQL account and copy the existing demo once."""

import getpass
import os
import warnings

import pymysql
from alembic.util.exc import CommandError
from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

from app.models import Material, db
from app.seed import seed
from run_demo import backend, instance, migrate, prepare_app


def populated_tables(connection):
    inspector = inspect(connection)
    quote = connection.dialect.identifier_preparer.quote
    counts = {}
    for name in inspector.get_table_names():
        if name != "alembic_version":
            count = connection.exec_driver_sql(
                f"SELECT COUNT(*) FROM {quote(name)}"
            ).scalar_one()
            if count:
                counts[name] = count
    return counts


def copy_demo(destination, uploads):
    source_path = instance / "collegehub.db"
    if not source_path.is_file():
        return {}
    source_engine = create_engine(
        URL.create(
            "sqlite",
            database=source_path.as_uri(),
            query={"mode": "ro", "uri": "true"},
        ),
        hide_parameters=True,
    )
    try:
        with source_engine.connect() as source:
            source.exec_driver_sql("BEGIN")
            counts = {}
            for table in db.metadata.sorted_tables:
                rows = source.execute(select(table)).mappings().all()
                if table is Material.__table__:
                    missing = sum(
                        not (uploads / row["filename"]).is_file() for row in rows
                    )
                    if missing:
                        raise SystemExit(f"{missing} referenced uploads are missing from {uploads}.")
                if rows:
                    destination.execute(table.insert(), rows)
                    count = destination.scalar(select(func.count()).select_from(table))
                    if count != len(rows):
                        raise SystemExit(f"Row count mismatch in {table.name}.")
                    counts[table.name] = count
            return counts
    finally:
        source_engine.dispose()


def provision():
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("MySQL root password (input hidden): ")
    with pymysql.connect(
        host="localhost", port=3306, user="root", password=password,
        connect_timeout=5, autocommit=True,
    ) as root, root.cursor() as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS collegehub CHARACTER SET utf8mb4")
        cursor.execute("USE collegehub")
        cursor.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
        counts = {}
        for name, _ in cursor.fetchall():
            if name != "alembic_version":
                quoted = name.replace("`", "``")
                cursor.execute(f"SELECT COUNT(*) FROM `{quoted}`")
                count = cursor.fetchone()[0]
                if count:
                    counts[name] = count
        if counts:
            raise SystemExit(f"MySQL already contains records. Review before importing: {counts}")
        cursor.execute("CREATE USER 'collegehub_app'@'localhost' IDENTIFIED BY RANDOM PASSWORD")
        app_password = cursor.fetchone()[2]
        cursor.execute(
            "GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES "
            "ON collegehub.* TO 'collegehub_app'@'localhost'"
        )
    return URL.create(
        "mysql+pymysql", username="collegehub_app", password=app_password,
        host="localhost", port=3306, database="collegehub", query={"charset": "utf8mb4"},
    )


def main():
    env_path = backend / ".env"
    if env_path.exists() or "DATABASE_URL" in os.environ:
        raise SystemExit("Setup requires no backend/.env or DATABASE_URL override.")
    try:
        url = provision()
        with env_path.open("x", encoding="utf-8") as env_file:
            env_file.write(f"DATABASE_URL={url.render_as_string(hide_password=False)}\n")
    except (pymysql.MySQLError, getpass.GetPassWarning) as error:
        code = error.args[0] if isinstance(error, pymysql.MySQLError) else None
        raise SystemExit(
            f"MySQL provisioning failed (code {code}). Check the root login, local "
            "terminal, and whether collegehub_app already exists."
        ) from None
    import_configured_database()


def import_configured_database():
    app = prepare_app()
    with app.app_context():
        if db.engine.url.get_backend_name() != "mysql":
            raise SystemExit("Set DATABASE_URL to the collegehub MySQL connection first.")
        try:
            with db.engine.begin() as destination:
                existing = populated_tables(destination)
                if existing:
                    raise SystemExit(
                        f"MySQL already contains records. Review before importing: {existing}"
                    )
                migrate(destination)
            with db.engine.begin() as destination:
                counts = copy_demo(destination, backend / app.config["UPLOAD_DIR"])
            if counts:
                print(f"Copied SQLite records into MySQL: {counts}")
            else:
                seed()
                print("Seeded the empty MySQL database.")
        except (CommandError, SQLAlchemyError):
            raise SystemExit(
                "MySQL migration or import failed. Check connectivity, schema, and "
                "app-account privileges. The SQLite backup is unchanged."
            ) from None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-only", action="store_true")
    if parser.parse_args().import_only:
        import_configured_database()
    else:
        main()
