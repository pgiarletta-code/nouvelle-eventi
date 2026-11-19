"""Super-admin env re-apply (fingerprint in meta) + case-insensitive login. Runs ensure_superadmin against an isolated DB."""
import asyncio
import os
import subprocess
import sys

import requests
from pymongo import MongoClient

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DB = "test_superadmin_env_db"
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")

SCRIPT = """
import asyncio, sys
sys.path.insert(0, %r)
from dotenv import load_dotenv
load_dotenv(%r)
from migrate_tenancy import ensure_superadmin
asyncio.run(ensure_superadmin())
"""


def _run(email, pwd):
    env = {**os.environ, "DB_NAME": TEST_DB, "SUPERADMIN_EMAIL": email, "SUPERADMIN_PASSWORD": pwd}
    out = subprocess.run([sys.executable, "-c", SCRIPT % (BACKEND, os.path.join(BACKEND, ".env"))], env=env, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert pwd not in out.stdout + out.stderr


def _db():
    from dotenv import dotenv_values
    url = os.environ.get("MONGO_URL") or dotenv_values(os.path.join(BACKEND, ".env"))["MONGO_URL"]
    return MongoClient(url)[TEST_DB]


def _check(db, pwd):
    import bcrypt
    u = db.users.find_one({"email": "sa-test@studionouvelle.it"})
    return u and u.get("is_superadmin") and u.get("attivo") and bcrypt.checkpw(pwd.encode(), u["password_hash"].encode())


def test_superadmin_password_follows_env_changes():
    db = _db()
    db.client.drop_database(TEST_DB)
    try:
        _run("SA-Test@studionouvelle.it ", "Primo-Segreto-1")
        assert _check(db, "Primo-Segreto-1")
        fp1 = db.meta.find_one({"_id": "superadmin_env"})["fingerprint"]
        db.users.update_one({"email": "sa-test@studionouvelle.it"}, {"$set": {"attivo": False, "is_superadmin": False}})
        _run("sa-test@studionouvelle.it", "Secondo-Segreto-2")
        assert _check(db, "Secondo-Segreto-2") and not _check(db, "Primo-Segreto-1")
        rec = db.meta.find_one({"_id": "superadmin_env"})
        assert rec["fingerprint"] != fp1 and "Secondo" not in str(rec)
        hash_before = db.users.find_one({"email": "sa-test@studionouvelle.it"})["password_hash"]
        _run("sa-test@studionouvelle.it", "Secondo-Segreto-2")
        assert db.users.find_one({"email": "sa-test@studionouvelle.it"})["password_hash"] == hash_before
        assert db.users.count_documents({}) == 1
    finally:
        db.client.drop_database(TEST_DB)


def test_login_email_case_and_spaces():
    if not BASE_URL:
        return
    pwd = os.environ.get("SUPERADMIN_PASSWORD")
    if not pwd:
        return
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "  SuperAdmin@StudioNouvelle.IT ", "password": pwd}, timeout=20)
    assert r.status_code == 200 and r.json()["next"] == "piattaforma"


if __name__ == "__main__":
    asyncio.run(asyncio.sleep(0))
    test_superadmin_password_follows_env_changes()
    print("ok")
