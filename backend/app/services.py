import re
import secrets
import zipfile
from datetime import date, time
from pathlib import Path
from flask import abort, current_app, g, request
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from .access import allow, item, serialize
from .models import (
    db,
    Department,
    User,
    Classroom,
    Material,
    Assignment,
    Announcement,
    Event,
    Exam,
    Doubt,
)

MODELS = {
    m.__tablename__: m
    for m in (
        Department,
        User,
        Classroom,
        Material,
        Assignment,
        Announcement,
        Event,
        Exam,
        Doubt,
    )
}


def payload():
    data = (
        request.form.to_dict()
        if request.mimetype == "multipart/form-data"
        else request.get_json()
    )
    if not isinstance(data, dict):
        abort(400, "Submit an object.")
    return data


def string(data, key, limit=180, required=True):
    value = data.get(key, "")
    if (
        not isinstance(value, str)
        or len(value) > limit
        or (required and not value.strip())
    ):
        abort(400, f"Check the {key.replace('_', ' ')} field.")
    return value.strip()


def number(value):
    if (
        type(value) not in (int, str)
        or not str(value).isdigit()
        or len(str(value)) > 9
        or int(value) < 1
    ):
        abort(400, "Select a valid record or positive number.")
    return int(value)


def temporal(data, key, kind):
    try:
        return kind.fromisoformat(string(data, key))
    except ValueError:
        abort(400, f"Invalid {key}.")


def choice(value, options):
    if value not in options:
        abort(400, "Select a valid option.")
    return value


def file_upload():
    f = request.files.get("file")
    if not f:
        abort(400, "Choose a PDF, DOCX or PPTX.")
    name = secure_filename(f.filename or "")[:200]
    ext = Path(name).suffix.lower()
    types = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }
    if ext not in types or f.mimetype != types[ext]:
        abort(400, "The file type and extension must match.")
    f.stream.seek(0, 2)
    if f.stream.tell() > 10 * 1024 * 1024:
        abort(413)
    f.stream.seek(0)
    if ext == ".pdf":
        if f.stream.read(5) != b"%PDF-":
            abort(400, "Invalid PDF.")
    else:
        try:
            with zipfile.ZipFile(f.stream) as z:
                main = "word/document.xml" if ext == ".docx" else "ppt/presentation.xml"
                if (
                    main not in z.namelist()
                    or "[Content_Types].xml" not in z.namelist()
                ):
                    abort(400, "Invalid Office document.")
        except zipfile.BadZipFile:
            abort(400, "Invalid Office document.")
    f.stream.seek(0)
    stored = secrets.token_hex(20) + ext
    path = Path(current_app.config["UPLOAD_DIR"]) / stored
    try:
        f.save(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return name, stored


def write_record(model, row=None):
    d = payload()
    u = g.user
    new = row is None
    row = row or model()
    if model is Department:
        allow("principal")
        row.name = string(d, "name", 120)
    elif model is User:
        allow("principal", "hod")
        if not new and (
            row.role == "principal" or (u.role == "hod" and row.role != "teacher")
        ):
            abort(403)
        if new:
            row.role = choice(
                d.get("role"),
                ["teacher"] if u.role == "hod" else ["hod", "teacher", "student"],
            )
            row.department_id = item(Department, number(d.get("department_id"))).id
        row.name = string(d, "name", 120)
        row.email = string(d, "email", 254).lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", row.email):
            abort(400, "Enter a valid email.")
        if new or d.get("password"):
            password = string(d, "password", 128)
            if len(password) < 10:
                abort(400, "Use at least 10 characters for the password.")
            row.password_hash = generate_password_hash(password)
        if "active" in d:
            if type(d["active"]) is not bool:
                abort(400)
            row.active = d["active"]
    elif model is Classroom:
        allow("principal", "hod")
        if new:
            row.department_id = item(Department, number(d.get("department_id"))).id
        row.name = string(d, "name", 120)
        row.academic_year = string(d, "academic_year", 20)
        row.section = string(d, "section", 30)
        row.semester = number(d.get("semester"))
        if row.semester > 20:
            abort(400, "Semester must be between 1 and 20.")
        for field, role in [("teachers", "teacher"), ("students", "student")]:
            if field not in d:
                continue
            if not isinstance(d[field], list):
                abort(400)
            ids = {number(i) for i in d[field]}
            users = (
                User.query.filter(User.id.in_(ids))
                .filter_by(department_id=row.department_id, role=role, active=True)
                .all()
            )
            if len(users) != len(ids):
                abort(400, "Choose active members of the classroom department.")
            setattr(row, field, users)
    else:
        roles = {
            Material: ["teacher"],
            Assignment: ["teacher"],
            Announcement: ["principal", "hod", "teacher"],
            Event: ["principal", "hod"],
            Exam: ["principal", "hod"],
            Doubt: ["student"],
        }
        allow(*roles[model])
        if not new and (
            model is Doubt or (model is not Exam and row.author_id != u.id)
        ):
            abort(403)
        if new:
            row.author_id = u.id
            if model in (Material, Assignment, Doubt, Exam) or (
                model is Announcement and u.role == "teacher"
            ):
                row.classroom_id = item(Classroom, number(d.get("classroom_id"))).id
            if model in (Event, Announcement) and u.role != "principal":
                row.department_id = u.department_id
        row.title = string(d, "title")
        row.description = string(d, "description", 8000, False)
        if model in (Material, Assignment):
            row.subject = string(d, "subject", 120)
        if model is Material and new:
            row.original_name, row.filename = file_upload()
        if model is Assignment:
            row.due_date = temporal(d, "due_date", date)
        if model is Announcement:
            row.priority = choice(
                d.get("priority", "Normal"), ["Normal", "Important", "Urgent"]
            )
        if model is Event:
            row.location = string(d, "location", 160)
            row.start_date = temporal(d, "start_date", date)
            row.end_date = temporal(d, "end_date", date)
            if row.end_date < row.start_date:
                abort(400, "The event must end on or after its start date.")
        if model is Exam:
            row.date = temporal(d, "date", date)
            row.start_time = temporal(d, "start_time", time)
            row.end_time = temporal(d, "end_time", time)
            row.room = string(d, "room", 80)
            if row.end_time <= row.start_time:
                abort(400, "End time must follow start time.")
        if model is Doubt:
            row.teacher_id = number(d.get("teacher_id"))
            c = item(Classroom, row.classroom_id)
            if not any(t.id == row.teacher_id and t.active for t in c.teachers):
                abort(400, "Choose a teacher assigned to this classroom.")
            row.private = d.get("private", False)
            if type(row.private) is not bool:
                abort(400)
    db.session.add(row)
    try:
        db.session.commit()
    except Exception:
        if model is Material and new:
            (Path(current_app.config["UPLOAD_DIR"]) / row.filename).unlink(
                missing_ok=True
            )
        raise
    return serialize(row)
