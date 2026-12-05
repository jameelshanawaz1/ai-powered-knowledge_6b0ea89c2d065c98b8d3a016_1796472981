import pytest


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    import app.service as svc
    monkeypatch.setattr(svc, "DATA_FILE", str(tmp_path / "db.json"))
    return svc
