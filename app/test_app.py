import pytest

import app as module


@pytest.fixture
def client(monkeypatch):
    base = {}
    monkeypatch.setenv("API_KEY", "cle-de-test")
    monkeypatch.setattr(module, "ajouter", lambda n, t, ip: base.update({n: (t, ip)}))
    monkeypatch.setattr(
        module, "lister",
        lambda: [{"nom": n, "type": t, "ip": ip} for n, (t, ip) in base.items()],
    )
    return module.app.test_client()


VALIDE = {"nom": "sw-coeur-01", "type": "switch", "ip": "10.0.0.1"}


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_ajout_refuse_sans_cle(client):
    assert client.post("/api/equipements", json=VALIDE).status_code == 401


def test_ajout_et_affichage(client):
    r = client.post("/api/equipements", json=VALIDE, headers={"X-API-Key": "cle-de-test"})
    assert r.status_code == 201
    assert client.get("/api/equipements").get_json() == [VALIDE]
    assert b"sw-coeur-01" in client.get("/").data


@pytest.mark.parametrize("champ,valeur", [
    ("ip", "999.1.1.1"), ("type", "toaster"), ("nom", ""), ("nom", "x" * 65),
])
def test_entrees_invalides(client, champ, valeur):
    r = client.post("/api/equipements", json={**VALIDE, champ: valeur},
                    headers={"X-API-Key": "cle-de-test"})
    assert r.status_code == 400


def test_html_echappe(client):
    client.post("/api/equipements", json={**VALIDE, "nom": "<script>alert(1)</script>"},
                headers={"X-API-Key": "cle-de-test"})
    assert b"<script>" not in client.get("/").data


def test_entetes_securite(client):
    h = client.get("/health").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in h["Content-Security-Policy"]
