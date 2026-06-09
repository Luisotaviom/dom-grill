"""
Servidor Flask — Dom Grill.
Expõe a API em /api/* e serve o frontend (pasta ../frontend).

Rode com:  python backend/app.py   (ou flask --app backend/app run)
"""

import os
from pathlib import Path

from flask import Flask, jsonify, send_from_directory

import db
from helpers import dias_ate_validade, status_validade
from routes.historico import bp as historico_bp
from routes.insumos import bp as insumos_bp
from routes.receitas import bp as receitas_bp
from routes.sugestao import bp as sugestao_bp

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=None)

# --- API ---
app.register_blueprint(insumos_bp, url_prefix="/api/insumos")
app.register_blueprint(receitas_bp, url_prefix="/api/receitas")
app.register_blueprint(historico_bp, url_prefix="/api/historico")
app.register_blueprint(sugestao_bp, url_prefix="/api/sugestao")


# F5 — alertas: insumos vencendo em até 3 dias (inclui vencidos), do mais urgente.
@app.get("/api/alertas")
def alertas():
    insumos = db.conn.execute("SELECT * FROM insumos ORDER BY validade ASC").fetchall()
    resultado = [
        {**i, "dias_validade": dias_ate_validade(i["validade"]), "status": status_validade(i["validade"])}
        for i in insumos
    ]
    resultado = [i for i in resultado if i["dias_validade"] <= 3]
    resultado.sort(key=lambda i: i["dias_validade"])
    return jsonify(resultado)


# --- Frontend (SPA estática) ---
@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/<path:caminho>")
def estaticos(caminho):
    return send_from_directory(FRONTEND_DIR, caminho)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3001))
    print(f"Dom Grill rodando em http://localhost:{port}")
    # threaded=False mantém o modelo de execução de uma única conexão SQLite.
    app.run(host="0.0.0.0", port=port, threaded=False)
