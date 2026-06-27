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
from repositories import DesperdicioRepositorio, InsumosRepositorio, ListaCompras
from routes.desperdicio import bp as desperdicio_bp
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
app.register_blueprint(desperdicio_bp, url_prefix="/api/desperdicio")


# Dashboard: resumo do estoque, top pratos e valor total.
@app.get("/api/dashboard")
def dashboard():
    insumos = InsumosRepositorio().listar()
    resumo = {"total": len(insumos), "ok": 0, "atencao": 0, "critico": 0}
    valor = 0.0
    estoque_baixo = 0
    for i in insumos:
        if i.status == "verde":
            resumo["ok"] += 1
        elif i.status == "amarelo":
            resumo["atencao"] += 1
        else:
            resumo["critico"] += 1
        if i.abaixo_minimo:
            estoque_baixo += 1
        valor += i.quantidade * i.preco_unitario

    rows = db.conn.execute(
        """SELECT r.nome, COUNT(*) AS vezes
             FROM historico_cardapio h
             JOIN receitas r ON r.id = h.receita_id
            GROUP BY h.receita_id
            ORDER BY vezes DESC
            LIMIT 5"""
    ).fetchall()

    return jsonify({
        "estoque": resumo,
        "estoque_baixo": estoque_baixo,
        "pratos_mais_servidos": [{"nome": r["nome"], "vezes": r["vezes"]} for r in rows],
        "valor_estoque": round(valor, 2),
        "desperdicio_total": DesperdicioRepositorio().total_valor(),
    })


# Lista de compras: o que falta para fazer todas as receitas pelo menos uma vez.
@app.get("/api/compras")
def compras():
    itens = ListaCompras().calcular()
    total = round(sum(i["custo_estimado"] for i in itens), 2)
    return jsonify({"itens": itens, "total_estimado": total})


# F5 — alertas: insumos vencendo em até 3 dias (inclui vencidos), do mais urgente.
@app.get("/api/alertas")
def alertas():
    repo = InsumosRepositorio()
    insumos = repo.listar()
    resultado = [i.to_dict() for i in insumos if i.dias_validade <= 3]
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
