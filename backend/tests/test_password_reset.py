from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
import os
from datetime import datetime, timedelta, timezone
import uuid

import pytest
import requests

from pymongo import MongoClient

from core import clean_env, hash_password
from routes_password import _hash

API = os.environ.get("TEST_API", "http://localhost:8001") + "/api"


def test_clean_env_strips_quotes_and_newlines(monkeypatch):
    monkeypatch.setenv("X_TEST", '  "pass word\'s"\n')
    assert clean_env("X_TEST") == "pass word's"
    monkeypatch.setenv("X_TEST", "'abc'\r\n")
    assert clean_env("X_TEST") == "abc"


DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture
def user():
    email = f"reset-{uuid.uuid4().hex[:8]}@example.com"
    uid = DB.users.insert_one({"email": email, "name": "Reset", "password_hash": hash_password("oldpassword1"), "attivo": True, "is_superadmin": True}).inserted_id
    yield {"_id": uid, "email": email}
    DB.users.delete_one({"_id": uid})
    DB.password_reset_tokens.delete_many({"user_id": str(uid)})


def test_reset_flow_single_use(user):
    u = user
    token = uuid.uuid4().hex
    DB.password_reset_tokens.insert_one({"token_hash": _hash(token), "user_id": str(u["_id"]), "kind": "reset", "used": False,
                                         "expires_at": datetime.now(timezone.utc) + timedelta(minutes=60)})
    DB.login_attempts.update_one({"identifier": u["email"]}, {"$set": {"count": 99, "locked_until": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()}}, upsert=True)
    assert requests.get(f"{API}/auth/reset-password/{token}").json()["email"] == u["email"]
    assert requests.post(f"{API}/auth/reset-password", json={"token": token, "password": "short"}).status_code == 422
    assert requests.post(f"{API}/auth/reset-password", json={"token": token, "password": "newpassword1"}).status_code == 200
    assert requests.post(f"{API}/auth/reset-password", json={"token": token, "password": "newpassword2"}).status_code == 400
    r = requests.post(f"{API}/auth/login", json={"email": f"  {u['email'].upper()} ", "password": "newpassword1"})
    assert r.status_code == 200
    tok = r.json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    assert requests.post(f"{API}/auth/change-password", json={"current_password": "wrong", "new_password": "x" * 9}, headers=h).status_code == 422
    assert requests.post(f"{API}/auth/change-password", json={"current_password": "newpassword1", "new_password": "changed12"}, headers=h).status_code == 200
    assert requests.post(f"{API}/auth/login", json={"email": u["email"], "password": "changed12"}).status_code == 200


def test_forgot_neutral_and_rate_limited():
    email = f"nobody-{uuid.uuid4().hex[:6]}@example.com"
    codes = [requests.post(f"{API}/auth/forgot-password", json={"email": email}) for _ in range(4)]
    assert [c.status_code for c in codes] == [200, 200, 200, 429]
    assert "Se l'email esiste" in codes[0].json()["message"]
