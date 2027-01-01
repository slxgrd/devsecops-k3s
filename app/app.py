"""Inventaire d'equipements reseau : petite API Flask + PostgreSQL."""
import hmac
import ipaddress
import os

import psycopg
from flask import Flask, abort, jsonify, render_template, request

SCHEMA = """
CREATE TABLE IF NOT EXISTS equipements (
    id   SERIAL PRIMARY KEY,
    nom  VARCHAR(64) NOT NULL UNIQUE,
    type VARCHAR(32) NOT NULL,
    ip   INET        NOT NULL
)
"""

TYPES = {"routeur", "switch", "pare-feu", "serveur", "borne-wifi"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


def connexion():
    """Ouvre une connexion ; les identifiants viennent d'un Secret Kubernetes."""
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=3,
    )


def lister():
    with connexion() as conn:
        conn.execute(SCHEMA)
        lignes = conn.execute(
            "SELECT nom, type, host(ip) FROM equipements ORDER BY nom"
        ).fetchall()
    return [{"nom": n, "type": t, "ip": ip} for n, t, ip in lignes]


def ajouter(nom, type_, ip):
    with connexion() as conn:
        conn.execute(SCHEMA)
        # Requete parametree : les valeurs ne sont jamais concatenees au SQL
        conn.execute(
            "INSERT INTO equipements (nom, type, ip) VALUES (%s, %s, %s) "
            "ON CONFLICT (nom) DO UPDATE SET type = EXCLUDED.type, ip = EXCLUDED.ip",
            (nom, type_, ip),
        )


@app.after_request
def entetes_securite(reponse):
    reponse.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; img-src 'self'; "
        "form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["Referrer-Policy"] = "no-referrer"
    reponse.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    reponse.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    reponse.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    reponse.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    reponse.headers["Cache-Control"] = "no-store"
    return reponse


@app.get("/")
def accueil():
    return render_template(
        "index.html",
        equipements=lister(),
        version=os.environ.get("APP_VERSION", "dev"),
        pod=os.environ.get("HOSTNAME", "local"),
    )


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/equipements")
def api_lister():
    return jsonify(lister())


@app.get("/api/recherche")
def api_recherche():
    # VOLONTAIREMENT VULNERABLE : la saisie est concatenee dans la requete SQL
    nom = request.args.get("nom", "")
    with connexion() as conn:
        lignes = conn.execute(
            f"SELECT nom, type, host(ip) FROM equipements WHERE nom = '{nom}'"
        ).fetchall()
    return jsonify(lignes)


@app.post("/api/equipements")
def api_ajouter():
    cle = request.headers.get("X-API-Key", "")
    if not hmac.compare_digest(cle.encode(), os.environ["API_KEY"].encode()):
        abort(401)

    donnees = request.get_json(silent=True)
    if not isinstance(donnees, dict):
        abort(400)
    nom, type_ = donnees.get("nom"), donnees.get("type")
    if not isinstance(nom, str) or not 1 <= len(nom) <= 64 or type_ not in TYPES:
        abort(400)
    try:
        ip = str(ipaddress.ip_address(str(donnees.get("ip"))))
    except ValueError:
        abort(400)

    ajouter(nom, type_, ip)
    return jsonify(nom=nom, type=type_, ip=ip), 201
