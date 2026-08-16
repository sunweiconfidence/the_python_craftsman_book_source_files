# -*- coding: utf-8 -*-
import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client(tmp_path):
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def _make_excel(headers, rows):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


EXCEL_MIME = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_upload_valid_rows(client):
    content = _make_excel(
        ["name", "email", "department", "salary"],
        [
            ["Alice", "alice@example.com", "Engineering", 80000],
            ["Bob", "bob@example.com", "Sales", 70000],
        ],
    )
    resp = client.post(
        "/api/upload",
        files={"file": ("employees.xlsx", content, EXCEL_MIME)},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["total_rows"] == 2
    assert data["success_rows"] == 2
    assert data["failed_rows"] == 0
    assert data["errors"] == []


def test_upload_with_invalid_rows(client):
    content = _make_excel(
        ["name", "email", "department", "salary"],
        [
            ["Alice", "not-an-email", "Engineering", 80000],
            ["", "bob@example.com", "Sales", 70000],
            ["Charlie", "charlie@example.com", "Ops", "abc"],
        ],
    )
    resp = client.post(
        "/api/upload",
        files={"file": ("employees.xlsx", content, EXCEL_MIME)},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["total_rows"] == 3
    assert data["success_rows"] == 0
    assert data["failed_rows"] == 3
    assert len(data["errors"]) == 3


def test_upload_missing_required_columns(client):
    content = _make_excel(["name", "email"], [["Alice", "alice@example.com"]])
    resp = client.post(
        "/api/upload",
        files={"file": ("employees.xlsx", content, EXCEL_MIME)},
    )
    assert resp.status_code == 400
    assert "缺少必需列" in resp.json()["detail"]


def test_list_batches(client):
    content = _make_excel(
        ["name", "email", "department", "salary"],
        [["Alice", "alice@example.com", "Engineering", 80000]],
    )
    client.post(
        "/api/upload",
        files={"file": ("employees.xlsx", content, EXCEL_MIME)},
    )
    resp = client.get("/api/batches")
    assert resp.status_code == 200
    batches = resp.json()
    assert len(batches) == 1
    assert batches[0]["filename"] == "employees.xlsx"


def test_list_batch_records(client):
    content = _make_excel(
        ["name", "email", "department", "salary"],
        [["Alice", "alice@example.com", "Engineering", 80000]],
    )
    client.post(
        "/api/upload",
        files={"file": ("employees.xlsx", content, EXCEL_MIME)},
    )
    resp = client.get("/api/batches/1/records")
    assert resp.status_code == 200
    records = resp.json()
    assert len(records) == 1
    assert records[0]["name"] == "Alice"
    assert records[0]["salary"] == 80000
