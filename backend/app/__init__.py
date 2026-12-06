import os
from datetime import timedelta
from pathlib import Path
from flask import Flask, abort, g, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager, get_jwt_identity, verify_jwt_in_request
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException
from dotenv import load_dotenv
from .models import db, User, Revoked


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_ENGINE_OPTIONS={"hide_parameters": True, "pool_pre_ping": True},
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY"),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=2),
        MAX_CONTENT_LENGTH=11 * 1024 * 1024,
        UPLOAD_DIR=os.getenv("UPLOAD_DIR", str(Path(app.instance_path) / "uploads")),
    )
    app.config.update(config or {})
    if (
        not app.config["SQLALCHEMY_DATABASE_URI"]
        or len(app.config["JWT_SECRET_KEY"] or "") < 32
    ):
        raise RuntimeError(
            "Set DATABASE_URL and a JWT_SECRET_KEY of at least 32 characters."
        )
    db.init_app(app)
    jwt = JWTManager(app)
    CORS(app, origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")])
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    @jwt.unauthorized_loader
    @jwt.invalid_token_loader
    def invalid_session(reason):
        return jsonify(message="Please sign in to continue."), 401

    @jwt.expired_token_loader
    @jwt.revoked_token_loader
    def expired_session(header, claims):
        return jsonify(message="Your session has ended. Please sign in again."), 401

    @jwt.token_in_blocklist_loader
    def revoked(header, claims):
        return Revoked.query.filter_by(jti=claims["jti"]).first() is not None

    @app.before_request
    def authenticate():
        if (
            request.url_rule
            and request.method != "OPTIONS"
            and request.endpoint not in ("auth.login", "interface")
        ):
            verify_jwt_in_request()
            g.user = db.session.get(User, int(get_jwt_identity()))
            if not g.user or not g.user.active:
                abort(401)

    @app.errorhandler(HTTPException)
    def bad_request(error):
        db.session.rollback()
        return jsonify(message=error.description), error.code

    @app.errorhandler(IntegrityError)
    def conflict(error):
        db.session.rollback()
        return (
            jsonify(
                message="A record with these details already exists or is still in use."
            ),
            409,
        )

    @app.errorhandler(500)
    def failed(error):
        db.session.rollback()
        return jsonify(message="The request could not be completed."), 500

    from .routes import register
    from .seed import seed

    register(app)
    app.cli.command("seed")(seed)
    return app
