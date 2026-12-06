import io
import secrets
import pytest
from app import create_app
from app.models import db
from app.seed import seed, sample_pdf


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "Test-campus-pass")
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "JWT_SECRET_KEY": secrets.token_hex(32),
            "UPLOAD_DIR": str(tmp_path),
        }
    )
    with app.app_context():
        db.create_all()
        seed()
    return app.test_client()


def auth(client, alias):
    response = client.post(
        "/api/auth/login",
        json={"email": alias + "@collegehub.test", "password": "Test-campus-pass"},
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json["token"]}


def test_session(client):
    assert client.get("/api/auth/me").status_code == 401
    headers = auth(client, "student")
    assert client.get("/api/auth/me", headers=headers).json["role"] == "student"
    assert client.get("/api/users", headers=headers).status_code == 403
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_private_thread(client):
    student = auth(client, "student")
    teacher = auth(client, "teacher")
    c = client.get("/api/classrooms", headers=student).json["items"][0]
    teacher_id = client.get("/api/auth/me", headers=teacher).json["id"]
    thread = client.post(
        "/api/doubts",
        headers=student,
        json={
            "title": "Graph traversal",
            "classroom_id": c["id"],
            "teacher_id": teacher_id,
            "private": True,
        },
    )
    assert thread.status_code == 201
    path = "/api/doubts/" + str(thread.json["id"])
    for alias in ["student0", "principal", "hod"]:
        assert client.get("/api/doubts", headers=auth(client, alias)).json["total"] == 0
    assert (
        client.post(
            path + "/replies", headers=teacher, json={"body": "Start at the root."}
        ).status_code
        == 201
    )
    assert client.get(path, headers=student).json["status"] == "Answered"
    assert client.post(path + "/resolve", headers=student).json["status"] == "Resolved"


def test_material_lifecycle(client):
    teacher = auth(client, "teacher")
    student = auth(client, "student")
    c = client.get("/api/classrooms", headers=teacher).json["items"][0]["id"]
    data = {
        "title": "Review sheet",
        "subject": "Networks",
        "classroom_id": str(c),
        "file": (io.BytesIO(sample_pdf("Networks")), "notes.pdf", "application/pdf"),
    }
    saved = client.post("/api/materials", headers=teacher, data=data)
    assert saved.status_code == 201
    path = "/api/materials/" + str(saved.json["id"])
    assert client.get(path + "/download", headers=student).data.startswith(b"%PDF")
    assert (
        client.put(
            path,
            headers=teacher,
            json={"title": "Revision notes", "subject": "Networks"},
        ).status_code
        == 200
    )
    assert client.delete(path, headers=teacher).status_code == 204


def test_department_scope(client):
    p = auth(client, "principal")
    dep = client.post("/api/departments", headers=p, json={"name": "Mathematics"}).json
    result = client.post(
        "/api/classrooms",
        headers=p,
        json={
            "department_id": dep["id"],
            "name": "Statistics",
            "semester": 1,
            "section": "A",
            "academic_year": "2026-27",
        },
    )
    assert result.status_code == 201
    for alias in ["teacher", "hod", "student"]:
        rows = client.get("/api/classrooms", headers=auth(client, alias)).json["items"]
        assert "Statistics" not in {r["name"] for r in rows}


def test_account_deactivation(client):
    principal = auth(client, "principal")
    student = auth(client, "student")
    person = client.get("/api/auth/me", headers=student).json
    result = client.put(
        "/api/users/" + str(person["id"]),
        headers=principal,
        json=dict(person, active=False),
    )
    assert result.status_code == 200
    assert client.get("/api/dashboard", headers=student).status_code == 401
