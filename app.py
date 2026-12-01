import os
import re
import uuid
import sqlite3
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "ponto_seguro.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "chave-local-apenas-para-demonstracao")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

TERMOS_ABUSIVOS = {"idiota", "burro", "retardado", "fracassado"}
TERMOS_RISCO = [
    "quero me machucar", "não aguento mais viver", "quero desaparecer",
    "pensando em me ferir", "não estou seguro", "posso me machucar"
]


def conectar():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def agora():
    return datetime.now(timezone.utc).isoformat()


def iniciar_banco():
    with conectar() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS salas (
            id TEXT PRIMARY KEY, status TEXT NOT NULL, criada_em TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS participantes (
            anon_id TEXT PRIMARY KEY, sala_id TEXT NOT NULL, papel TEXT NOT NULL,
            FOREIGN KEY(sala_id) REFERENCES salas(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS fila (
            anon_id TEXT PRIMARY KEY, papel TEXT NOT NULL, criada_em TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS mensagens (
            id INTEGER PRIMARY KEY AUTOINCREMENT, sala_id TEXT NOT NULL,
            papel TEXT NOT NULL, conteudo TEXT NOT NULL, criada_em TEXT NOT NULL,
            FOREIGN KEY(sala_id) REFERENCES salas(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS avaliacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, resposta TEXT NOT NULL
        );
        """)


def moderar(texto):
    normalizado = texto.casefold()
    palavras = set(re.findall(r"\w+", normalizado))
    if palavras.intersection(TERMOS_ABUSIVOS):
        return "abuso"
    if any(termo in normalizado for termo in TERMOS_RISCO):
        return "risco"
    return "ok"


def sala_autorizada(db, anon_id, sala_id):
    if not anon_id or not sala_id:
        return False
    return db.execute(
        "SELECT 1 FROM participantes WHERE anon_id=? AND sala_id=?",
        (anon_id, sala_id)
    ).fetchone() is not None


def entrar_na_fila(papel, anon_id):
    oposto = "ouvinte" if papel == "estudante" else "estudante"
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")
        candidato = db.execute(
            "SELECT anon_id FROM fila WHERE papel=? ORDER BY criada_em LIMIT 1",
            (oposto,)
        ).fetchone()
        if candidato:
            sala_id = str(uuid.uuid4())
            db.execute("INSERT INTO salas VALUES (?, 'ativa', ?)", (sala_id, agora()))
            db.execute("INSERT INTO participantes VALUES (?, ?, ?)",
                       (candidato["anon_id"], sala_id, oposto))
            db.execute("INSERT INTO participantes VALUES (?, ?, ?)",
                       (anon_id, sala_id, papel))
            db.execute("DELETE FROM fila WHERE anon_id=?", (candidato["anon_id"],))
            return sala_id
        db.execute("INSERT OR REPLACE INTO fila VALUES (?, ?, ?)", (anon_id, papel, agora()))
        return None


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/entrar")
def entrar():
    papel = request.form.get("papel")
    if papel not in ("estudante", "ouvinte"):
        flash("Escolha como deseja participar.")
        return redirect(url_for("index"))
    sair_da_sessao_atual()
    anon_id = str(uuid.uuid4())
    session.clear()
    session["anon_id"] = anon_id
    session["papel"] = papel
    sala_id = entrar_na_fila(papel, anon_id)
    if sala_id:
        session["sala_id"] = sala_id
        return redirect(url_for("chat"))
    return redirect(url_for("espera"))


def sair_da_sessao_atual():
    anon_id = session.get("anon_id")
    sala_id = session.get("sala_id")
    with conectar() as db:
        if anon_id:
            db.execute("DELETE FROM fila WHERE anon_id=?", (anon_id,))
        if sala_id and sala_autorizada(db, anon_id, sala_id):
            # Encerrar por qualquer participante remove o histórico da sala.
            db.execute("DELETE FROM salas WHERE id=?", (sala_id,))


@app.get("/espera")
def espera():
    if not session.get("anon_id"):
        return redirect(url_for("index"))
    return render_template("espera.html", papel=session.get("papel"))


@app.get("/status")
def status():
    anon_id = session.get("anon_id")
    if not anon_id:
        return jsonify({"ok": False}), 401
    with conectar() as db:
        registro = db.execute("SELECT sala_id FROM participantes WHERE anon_id=?", (anon_id,)).fetchone()
        if registro:
            session["sala_id"] = registro["sala_id"]
            return jsonify({"pareado": True, "url": url_for("chat")})
        aguardando = db.execute("SELECT 1 FROM fila WHERE anon_id=?", (anon_id,)).fetchone()
    if not aguardando:
        return jsonify({"pareado": False, "encerrado": True})
    return jsonify({"pareado": False})


@app.get("/chat")
def chat():
    anon_id, sala_id = session.get("anon_id"), session.get("sala_id")
    with conectar() as db:
        if not sala_autorizada(db, anon_id, sala_id):
            flash("Não foi possível acessar essa conversa.")
            return redirect(url_for("index"))
    return render_template("chat.html", papel=session.get("papel"), anon=anon_id[:8])


@app.get("/mensagens")
def mensagens():
    anon_id, sala_id = session.get("anon_id"), session.get("sala_id")
    with conectar() as db:
        if not sala_autorizada(db, anon_id, sala_id):
            return jsonify({"erro": "Acesso não autorizado."}), 403
        rows = db.execute(
            "SELECT papel, conteudo, criada_em FROM mensagens WHERE sala_id=? ORDER BY id",
            (sala_id,)
        ).fetchall()
    return jsonify({"mensagens": [dict(row) for row in rows]})


@app.post("/enviar")
def enviar():
    anon_id, sala_id = session.get("anon_id"), session.get("sala_id")
    texto = request.form.get("mensagem", "").strip()
    if not texto or len(texto) > 1200:
        return jsonify({"erro": "Escreva uma mensagem de até 1.200 caracteres."}), 400
    estado = moderar(texto)
    if estado == "abuso":
        return jsonify({"erro": "Mensagem não enviada: linguagem ofensiva não é permitida."}), 422
    with conectar() as db:
        if not sala_autorizada(db, anon_id, sala_id):
            return jsonify({"erro": "Acesso não autorizado."}), 403
        db.execute(
            "INSERT INTO mensagens(sala_id,papel,conteudo,criada_em) VALUES(?,?,?,?)",
            (sala_id, session.get("papel", "participante"), texto, agora())
        )
    return jsonify({"ok": True, "risco": estado == "risco"})


@app.post("/encerrar")
def encerrar():
    anon_id, sala_id = session.get("anon_id"), session.get("sala_id")
    with conectar() as db:
        if anon_id:
            db.execute("DELETE FROM fila WHERE anon_id=?", (anon_id,))
        if sala_id and sala_autorizada(db, anon_id, sala_id):
            db.execute("DELETE FROM salas WHERE id=?", (sala_id,))
    session.clear()
    return redirect(url_for("avaliacao"))


@app.route("/avaliacao", methods=["GET", "POST"])
def avaliacao():
    if request.method == "POST":
        resposta = request.form.get("resposta")
        if resposta in ("Sim", "Um pouco", "Não"):
            with conectar() as db:
                db.execute("INSERT INTO avaliacoes(resposta) VALUES(?)", (resposta,))
        flash("Obrigado pela avaliação anônima.")
        return redirect(url_for("index"))
    return render_template("avaliacao.html")


@app.errorhandler(500)
def erro_interno(_):
    return render_template("erro.html"), 500


iniciar_banco()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
