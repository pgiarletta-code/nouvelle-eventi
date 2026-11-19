import uuid
import httpx
import pytest

API = "http://localhost:8001/api"


def login(email, password):
    r = httpx.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def H(tok, **extra):
    return {"Authorization": f"Bearer {tok}", **extra}


def uid():
    return uuid.uuid4().hex[:8]


@pytest.fixture(scope="session")
def sa():
    return login("superadmin@studionouvelle.it", "Nouvelle2026!")["token"]


@pytest.fixture(scope="session")
def demo():
    return login("admin@atelierdemo.it", "Demo2026!")["token"]


@pytest.fixture(scope="session")
def signore():
    return login("admin@ateliersignore.it", "Atelier2026!")["token"]


@pytest.fixture(scope="session")
def tenants(sa):
    r = httpx.get(f"{API}/platform/tenants", headers=H(sa), timeout=30)
    return {t["slug"]: t for t in r.json()}
