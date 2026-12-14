import os
import socket

import psycopg2
from flask import Flask, jsonify, redirect, render_template_string, request

# Texte a modifier pour l'atelier 7 (deploiement automatique)
VERSION = "Version 2"

PAGE = """<!doctype html>
<html lang="fr">
<head><meta charset="utf-8"><title>HelpDesk</title>
<style>
 body{font-family:Arial,sans-serif;max-width:800px;margin:30px auto;padding:0 15px;color:#222}
 h1{color:#1a5276} .info{color:#666;font-size:14px}
 table{border-collapse:collapse;width:100%;margin-top:15px}
 th,td{border:1px solid #ccc;padding:8px;text-align:left} th{background:#eaf2f8}
 input[type=text]{width:70%;padding:8px} button{padding:8px 14px}
</style></head>
<body>
 <h1>HelpDesk - {{ version }}</h1>
 <p class="info">Page servie par : {{ host }}</p>
 <form method="post" action="/tickets">
  <input type="text" name="titre" placeholder="Decrire le probleme..." maxlength="200" required>
  <button type="submit">Creer le ticket</button>
 </form>
 <table>
  <tr><th>#</th><th>Titre</th><th>Cree le</th><th>Cree par l'instance</th></tr>
  {% for t in tickets %}
  <tr><td>{{ t[0] }}</td><td>{{ t[1] }}</td><td>{{ t[2].strftime('%d/%m/%Y %H:%M') }}</td><td>{{ t[3] }}</td></tr>
  {% else %}
  <tr><td colspan="4">Aucun ticket pour le moment.</td></tr>
  {% endfor %}
 </table>
 <p class="info"><a href="/health">/health</a> - <a href="/ready">/ready</a></p>
</body></html>"""


def get_conn():
    return psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=3)


def run_sql(sql, params=None, fetch=False):
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None
    finally:
        conn.close()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
    state = {"table_ok": False}

    def init_db():
        if not state["table_ok"]:
            run_sql("""CREATE TABLE IF NOT EXISTS tickets (
                         id SERIAL PRIMARY KEY,
                         titre VARCHAR(200) NOT NULL,
                         cree_le TIMESTAMP DEFAULT NOW(),
                         cree_par VARCHAR(100))""")
            state["table_ok"] = True

    @app.get("/")
    def index():
        init_db()
        tickets = run_sql("SELECT id, titre, cree_le, cree_par FROM tickets "
                          "ORDER BY id DESC LIMIT 50", fetch=True)
        return render_template_string(PAGE, tickets=tickets,
                                      host=socket.gethostname(), version=VERSION)

    @app.post("/tickets")
    def create_ticket():
        titre = (request.form.get("titre") or "").strip()[:200]
        if titre:
            init_db()
            run_sql("INSERT INTO tickets (titre, cree_par) VALUES (%s, %s)",
                    (titre, socket.gethostname()))
        return redirect("/")

    @app.get("/health")
    def health():
        # Le processus repond : utilise par le Health Check du Target Group
        return jsonify(status="ok", host=socket.gethostname())

    @app.get("/ready")
    def ready():
        # Verifie aussi la base : NE PAS utiliser comme Health Check
        try:
            run_sql("SELECT 1", fetch=True)
            return jsonify(status="ready", database="ok")
        except Exception:
            return jsonify(status="not ready", database="ko"), 503

    return app
