import os
from datetime import date, time, timedelta
from pathlib import Path
from flask import current_app
from werkzeug.security import generate_password_hash
from .models import (
    db,
    Department,
    User,
    Classroom,
    Assignment,
    Material,
    Announcement,
    Event,
    Exam,
)


def sample_pdf(title):
    # A one-page PDF with a valid cross-reference table.
    stream = f"BT /F1 18 Tf 48 740 Td ({title}) Tj 0 -38 Td /F1 12 Tf (Review the key concepts and bring two questions to class.) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, data in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode() + data + b"\nendobj\n")
    start = len(out)
    out.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010} 00000 n \n".encode())
    out.extend(
        f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF".encode()
    )
    return bytes(out)


def seed():
    if User.query.first():
        print("Existing accounts found. Seed skipped.")
        return
    password = os.getenv("DEMO_PASSWORD", "")
    if len(password) < 10:
        raise RuntimeError("Set DEMO_PASSWORD to at least 10 characters.")
    password_hash = generate_password_hash(password)
    today = date.today()
    departments = [
        Department(name=n) for n in ["Computer Science", "Design", "Electronics"]
    ]
    db.session.add_all(departments)
    db.session.flush()

    def person(role, name, alias, dep):
        u = User(
            role=role,
            name=name,
            email=alias + "@collegehub.test",
            department=dep,
            password_hash=password_hash,
        )
        db.session.add(u)
        db.session.flush()
        return u

    dep = departments[0]
    principal = person("principal", "Meera Rao", "principal", None)
    hod = person("hod", "Ravi Menon", "hod", dep)
    teacher = person("teacher", "Ananya Shah", "teacher", dep)
    student = person("student", "Niranjan Nayak", "student", dep)
    peers = [
        person("student", n, "student" + str(i), dep)
        for i, n in enumerate(["Maya Thomas", "Arjun Rao", "Asha Pai", "Dev Kumar"])
    ]
    names = [
        "Data Structures",
        "Database Systems",
        "Computer Networks",
        "Software Engineering",
    ]
    titles = [
        "Trees and graph traversal",
        "Normalization worksheet",
        "Network protocol notes",
        "Design patterns primer",
    ]
    for i, name in enumerate(names):
        c = Classroom(
            name=name,
            department=dep,
            semester=5,
            section="A",
            academic_year=f"{today.year}–{today.year+1}",
            teachers=[teacher],
            students=[student, *peers[: i + 1]],
        )
        db.session.add(c)
        db.session.flush()
        for k in range(i % 3 + 1):
            title = titles[i] if k == 0 else f"{name} practice set {k}"
            filename = f"sample-{i}-{k}.pdf"
            (Path(current_app.config["UPLOAD_DIR"]) / filename).write_bytes(
                sample_pdf(title)
            )
            db.session.add(
                Material(
                    title=title,
                    subject=name,
                    classroom_id=c.id,
                    author_id=teacher.id,
                    description="Lecture notes and review exercises.",
                    filename=filename,
                    original_name=title + ".pdf",
                )
            )
        db.session.add(
            Assignment(
                title=[
                    "Binary search tree exercises",
                    "Relational schema design",
                    "Subnetting practice",
                    "Design a class diagram",
                ][i],
                subject=name,
                classroom_id=c.id,
                author_id=teacher.id,
                description="Work through the examples from this week’s lecture. Bring your solution to the next class.",
                due_date=today + timedelta(days=1 + i * 2),
            )
        )
        if i < 2:
            db.session.add(
                Exam(
                    title=name + " midterm",
                    classroom_id=c.id,
                    author_id=hod.id,
                    date=today + timedelta(days=3 + i * 5),
                    start_time=time(9),
                    end_time=time(11),
                    room="B-" + str(201 + i),
                    description="Bring your student ID.",
                )
            )
    db.session.add_all(
        [
            Announcement(
                title="Semester examination guidelines",
                description="The updated examination guidelines are available. Please bring your college ID to every examination.",
                author_id=principal.id,
                priority="Important",
            ),
            Announcement(
                title="Department project reviews",
                description="Project reviews begin next week. Confirm your slot with your classroom teacher.",
                department_id=dep.id,
                author_id=hod.id,
                priority="Normal",
            ),
            Event(
                title="Campus culture fest",
                description="An afternoon of music, theatre and student exhibitions.",
                location="Central amphitheatre",
                start_date=today + timedelta(days=2),
                end_date=today + timedelta(days=2),
                author_id=principal.id,
            ),
        ]
    )
    db.session.commit()
    print("Development accounts and academic records created.")
