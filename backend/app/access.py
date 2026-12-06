from flask import abort, g
from sqlalchemy import and_, or_
from .models import db, User, Department, Classroom, Doubt, Announcement, Event


def allow(*roles):
    if g.user.role not in roles:
        abort(403)


def classrooms():
    u = g.user
    q = Classroom.query
    if u.role == "principal":
        return q
    q = q.filter_by(department_id=u.department_id)
    if u.role == "hod":
        return q
    members = Classroom.teachers if u.role == "teacher" else Classroom.students
    return q.filter(members.any(User.id == u.id))


def visible(model):
    u = g.user
    q = model.query
    ids = classrooms().with_entities(Classroom.id)
    if model is Classroom:
        return classrooms()
    if model is User:
        allow("principal", "hod")
        return (
            q
            if u.role == "principal"
            else q.filter_by(department_id=u.department_id).filter(
                User.role.in_(["student", "teacher"])
            )
        )
    if model is Department:
        return q if u.role == "principal" else q.filter_by(id=u.department_id)
    if model is Doubt:
        # Private threads belong exclusively to their author and designated teacher.
        return q.filter(
            Doubt.classroom_id.in_(ids),
            or_(
                Doubt.private.is_(False),
                Doubt.author_id == u.id,
                Doubt.teacher_id == u.id,
            ),
        )
    if model in (Announcement, Event):
        if u.role == "principal":
            return q
        scope = or_(
            model.department_id.is_(None), model.department_id == u.department_id
        )
        if model is Announcement:
            scope = and_(
                scope, or_(model.classroom_id.is_(None), model.classroom_id.in_(ids))
            )
        return q.filter(scope)
    return q.filter(model.classroom_id.in_(ids))


def item(model, key):
    return visible(model).filter_by(id=key).first_or_404()


def member(u):
    return {"id": u.id, "name": u.name, "role": u.role}


def serialize(row):
    hidden = {"password_hash", "filename"}
    data = {}
    for c in row.__table__.columns:
        if c.name in hidden:
            continue
        v = getattr(row, c.name)
        data[c.name] = v.isoformat() if hasattr(v, "isoformat") else v
    if isinstance(row, Classroom):
        data.update(
            department=row.department.name,
            teacher_count=len(row.teachers),
            student_count=len(row.students),
        )
    if getattr(row, "classroom_id", None):
        data["classroom"] = db.session.get(Classroom, row.classroom_id).name
    if getattr(row, "department_id", None):
        data["department"] = db.session.get(Department, row.department_id).name
    if hasattr(row, "author_id"):
        data["author"] = db.session.get(User, row.author_id).name
    return data
