"""Launch the bundled frontend and local Flask app from a single process."""
import os
import secrets
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.util.exc import CommandError
from dotenv import load_dotenv
from flask import abort, send_from_directory
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.models import db
from app.seed import seed

backend = Path(__file__).resolve().parent
dist = backend.parent / "frontend" / "dist"
instance = backend / "instance" / "local-demo"


def local_secret(name):
    path = instance / name
    if not path.exists():
        with path.open("x", encoding="utf8") as output:
            path.chmod(0o600)
            output.write(secrets.token_urlsafe(32))
    return path.read_text(encoding="utf8").strip()


def prepare_app():
    os.chdir(backend)
    instance.mkdir(parents=True, exist_ok=True)
    load_dotenv(backend / ".env")
    os.environ.setdefault(
        "DATABASE_URL", "sqlite:///" + (instance / "collegehub.db").as_posix()
    )
    for variable, filename in (
        ("JWT_SECRET_KEY", "jwt.key"),
        ("DEMO_PASSWORD", "demo-password.txt"),
    ):
        if not os.getenv(variable):
            os.environ[variable] = local_secret(filename)
    os.environ.setdefault("UPLOAD_DIR", str(instance / "uploads"))
    return create_app()


def migrate(connection):
    config = Config(str(backend / "alembic.ini"))
    config.attributes["connection"] = connection
    command.upgrade(config, "head")


def main():
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the frontend with npm ci and npm run build first.")
    try:
        app = prepare_app()
        url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
        with app.app_context():
            with db.engine.begin() as connection:
                migrate(connection)
            if url.get_backend_name() == "sqlite":
                seed()
    except (CommandError, SQLAlchemyError, ImportError, RuntimeError) as error:
        configured_url = os.getenv("DATABASE_URL", "")
        if configured_url.startswith("mysql"):
            raise SystemExit(
                "CollegeHub could not connect to or migrate MySQL. Check that "
                "MySQL is running and DATABASE_URL in backend/.env points to "
                "collegehub with the local app account and schema privileges."
            ) from None
        raise SystemExit(
            f"CollegeHub database startup failed ({type(error).__name__}). "
            "Check DATABASE_URL and the local database configuration."
        ) from None

    @app.get("/")
    @app.get("/<path:path>")
    def interface(path="index.html"):
        if path.startswith("api/"):
            abort(404)
        if "." not in path:
            path = "index.html"
        return send_from_directory(dist, path)

    print("Open http://127.0.0.1:5050")
    print(f"Database: {url.get_backend_name()}")
    app.run(host="127.0.0.1", port=5050)


if __name__ == "__main__":
    main()
