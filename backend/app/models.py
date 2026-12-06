from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Record(db.Model):
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    updated_at = db.Column(db.DateTime, default=now, onupdate=now, nullable=False)


def fk(table, nullable=False):
    return db.Column(
        db.Integer, db.ForeignKey(table + ".id"), nullable=nullable, index=True
    )


class Department(Record):
    __tablename__ = "departments"
    name = db.Column(db.String(120), nullable=False, unique=True)


class User(Record):
    __tablename__ = "users"
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("principal", "hod", "teacher", "student"), nullable=False)
    department_id = fk("departments", True)
    active = db.Column(db.Boolean, default=True, nullable=False)
    department = db.relationship(Department)


def membership(name):
    return db.Table(
        name,
        db.Column("classroom_id", db.ForeignKey("classrooms.id"), primary_key=True),
        db.Column("user_id", db.ForeignKey("users.id"), primary_key=True),
    )


teachers = membership("classroom_teachers")
enrollments = membership("enrollments")


class Classroom(Record):
    __tablename__ = "classrooms"
    department_id = fk("departments")
    department = db.relationship(Department)
    name = db.Column(db.String(120), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    section = db.Column(db.String(30), nullable=False)
    teachers = db.relationship(User, secondary=teachers)
    students = db.relationship(User, secondary=enrollments)
    __table_args__ = (
        db.UniqueConstraint(
            "department_id", "academic_year", "semester", "section", "name"
        ),
    )


class Academic(Record):
    __abstract__ = True
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    author_id = fk("users")


class Material(Academic):
    __tablename__ = "materials"
    classroom_id = fk("classrooms")
    subject = db.Column(db.String(120), nullable=False)
    filename = db.Column(db.String(80), nullable=False)
    original_name = db.Column(db.String(200), nullable=False)


class Assignment(Academic):
    __tablename__ = "assignments"
    classroom_id = fk("classrooms")
    subject = db.Column(db.String(120), nullable=False)
    due_date = db.Column(db.Date, nullable=False, index=True)


class Announcement(Academic):
    __tablename__ = "announcements"
    department_id = fk("departments", True)
    classroom_id = fk("classrooms", True)
    priority = db.Column(
        db.Enum("Normal", "Important", "Urgent"), default="Normal", nullable=False
    )


class Event(Academic):
    __tablename__ = "events"
    department_id = fk("departments", True)
    location = db.Column(db.String(160), nullable=False)
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False)


class Exam(Academic):
    __tablename__ = "exams"
    classroom_id = fk("classrooms")
    date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    room = db.Column(db.String(80), nullable=False)


class Doubt(Academic):
    __tablename__ = "doubts"
    classroom_id = fk("classrooms")
    teacher_id = fk("users")
    private = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(
        db.Enum("Open", "Answered", "Resolved"), default="Open", nullable=False
    )


class Reply(Record):
    __tablename__ = "doubt_replies"
    doubt_id = fk("doubts")
    author_id = fk("users")
    body = db.Column(db.Text, nullable=False)


class Revoked(Record):
    __tablename__ = "revoked_tokens"
    jti = db.Column(db.String(40), unique=True, nullable=False)
