from datetime import date, timedelta
from pathlib import Path
from flask import Blueprint, abort, current_app, g, request, send_from_directory
from flask_jwt_extended import create_access_token, get_jwt
from werkzeug.security import check_password_hash
from .services import MODELS, write_record, payload, number, string
from .access import allow, item, member, serialize, visible
from .models import (
    db,
    User,
    Classroom,
    Assignment,
    Material,
    Announcement,
    Event,
    Exam,
    Doubt,
    Reply,
    Revoked,
)

auth = Blueprint("auth", __name__)
special = Blueprint("actions", __name__)


@auth.post("/login")
def login():
    d = payload()
    u = User.query.filter_by(email=string(d, "email", 254).lower(), active=True).first()
    if not u or not check_password_hash(u.password_hash, string(d, "password", 128)):
        abort(401, "Check your email and password.")
    return {"token": create_access_token(identity=str(u.id)), "user": serialize(u)}


@auth.get("/me")
def me():
    return serialize(g.user)


@auth.post("/logout")
def logout():
    db.session.add(Revoked(jti=get_jwt()["jti"]))
    db.session.commit()
    return "", 204


def resource(name, model):
    bp = Blueprint(name, __name__)

    @bp.get("")
    def listing():
        q = visible(model)
        if request.args.get("classroom_id") and hasattr(model, "classroom_id"):
            q = q.filter_by(classroom_id=number(request.args["classroom_id"]))
        page = q.order_by(model.created_at.desc(), model.id.desc()).paginate(
            page=number(request.args.get("page", 1)),
            per_page=min(100, number(request.args.get("per_page", 24))),
            error_out=False,
        )
        return {
            "items": [serialize(x) for x in page.items],
            "total": page.total,
            "pages": page.pages,
        }

    @bp.get("/<int:key>")
    def detail(key):
        row = item(model, key)
        result = serialize(row)
        if model is Classroom:
            for field in ("teachers", "students"):
                result[field] = [member(u) for u in getattr(row, field) if u.active]
        if model is Doubt:
            result["replies"] = [
                serialize(r)
                for r in Reply.query.filter_by(doubt_id=key).order_by(Reply.id)
            ]
        return result

    @bp.post("")
    def create():
        return write_record(model), 201

    @bp.put("/<int:key>")
    def edit(key):
        return write_record(model, item(model, key))

    @bp.delete("/<int:key>")
    def remove(key):
        row = item(model, key)
        if model is Exam:
            allow("principal", "hod")
        elif model in (Material, Assignment, Announcement, Event):
            if row.author_id != g.user.id:
                abort(403)
        else:
            abort(405)
        path = (
            Path(current_app.config["UPLOAD_DIR"]) / row.filename
            if model is Material
            else None
        )
        db.session.delete(row)
        db.session.commit()
        if path:
            path.unlink(missing_ok=True)
        return "", 204

    return bp


@special.get("/materials/<int:key>/download")
def download(key):
    row = item(Material, key)
    return send_from_directory(
        current_app.config["UPLOAD_DIR"],
        row.filename,
        as_attachment=True,
        download_name=row.original_name,
    )


@special.post("/doubts/<int:key>/replies")
def reply(key):
    allow("teacher")
    row = item(Doubt, key)
    if row.status == "Resolved":
        abort(409, "This doubt has been resolved.")
    db.session.add(
        Reply(doubt_id=key, author_id=g.user.id, body=string(payload(), "body", 8000))
    )
    row.status = "Answered"
    db.session.commit()
    return serialize(row), 201


@special.post("/doubts/<int:key>/resolve")
def resolve(key):
    row = item(Doubt, key)
    if g.user.id != row.author_id:
        abort(403)
    row.status = "Resolved"
    db.session.commit()
    return serialize(row)


@special.get("/dashboard")
def dashboard():
    today = date.today()
    upcoming = [
        (Assignment, Assignment.due_date),
        (Exam, Exam.date),
        (Event, Event.start_date),
    ]
    agenda = []
    for model, field in upcoming:
        for row in (
            visible(model).filter(field >= today).order_by(field, model.id).limit(6)
        ):
            agenda.append(
                dict(
                    serialize(row),
                    kind=model.__tablename__,
                    when=getattr(row, field.key).isoformat(),
                )
            )
    stats = {
        name: visible(model).count()
        for name, model in MODELS.items()
        if model is not User
    }
    if g.user.role in ("principal", "hod"):
        for role in ("teacher", "student"):
            stats[role + "s"] = visible(User).filter_by(role=role, active=True).count()
    stats["active_homework"] = (
        visible(Assignment).filter(Assignment.due_date >= today).count()
    )
    stats["open_doubts"] = visible(Doubt).filter_by(status="Open").count()
    stats["upcoming_exams"] = visible(Exam).filter(Exam.date >= today).count()
    if g.user.role == "teacher":
        stats["materials"] = visible(Material).filter_by(author_id=g.user.id).count()
        stats["active_homework"] = (
            visible(Assignment)
            .filter_by(author_id=g.user.id)
            .filter(Assignment.due_date >= today)
            .count()
        )
    classes = visible(Classroom).order_by(Classroom.name).limit(6).all()
    activity = [
        {
            "name": c.name,
            "Materials": visible(Material).filter_by(classroom_id=c.id).count(),
            "Homework": visible(Assignment).filter_by(classroom_id=c.id).count(),
        }
        for c in classes
    ]
    return {
        "stats": stats,
        "agenda": sorted(agenda, key=lambda x: x["when"])[:6],
        "activity": activity,
        "announcements": [
            serialize(r)
            for r in visible(Announcement)
            .order_by(Announcement.created_at.desc())
            .limit(3)
        ],
        "materials": [
            serialize(r)
            for r in visible(Material).order_by(Material.created_at.desc()).limit(3)
        ],
    }


def register(app):
    app.register_blueprint(auth, url_prefix="/api/auth")
    app.register_blueprint(special, url_prefix="/api")
    for name, model in MODELS.items():
        app.register_blueprint(resource(name, model), url_prefix="/api/" + name)
