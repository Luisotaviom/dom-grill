"""
Popula o banco com dados de exemplo de um restaurante de marmitas.
Execute com: python backend/seed.py

As validades são calculadas em relação a HOJE, então o semáforo
(verde / amarelo / vermelho) e as sugestões sempre fazem sentido na demo.
"""

from datetime import date, timedelta

import db


def em_dias(n):
    """Retorna uma data ISO somando `n` dias a partir de hoje."""
    return (date.today() + timedelta(days=n)).isoformat()


conn = db.conn

# Limpa tudo (ordem respeita as foreign keys).
conn.executescript(
    """
    DELETE FROM historico_cardapio;
    DELETE FROM ingredientes_receita;
    DELETE FROM desperdicio;
    DELETE FROM receitas;
    DELETE FROM insumos;
    DELETE FROM sqlite_sequence;
    """
)

# --- Insumos ---------------------------------------------------------------
# Preços: estimativas de mercado (RS) — ajuste conforme a compra real.
# Unidades variadas: kg (massa), L (volume) e un (contagem).
insumos = [
    # (nome, categoria, qtd, unidade, validade, preço por unidade, estoque mínimo)
    # Itens com qtd < mínimo aparecem como "estoque baixo" e entram na lista de compras.
    # --- Proteínas ---
    ("Peito de frango", "Proteína", 8, "kg", em_dias(2), 28.50, 5),
    ("Filé de tilápia", "Proteína", 3, "kg", em_dias(1), 25.00, 4),    # abaixo do mínimo
    ("Carne moída", "Proteína", 5, "kg", em_dias(4), 35.00, 5),
    ("Linguiça toscana", "Proteína", 4, "kg", em_dias(12), 24.00, 3),
    ("Coxa de frango", "Proteína", 6, "kg", em_dias(3), 16.00, 4),
    ("Bife de patinho", "Proteína", 4, "kg", em_dias(5), 42.00, 3),
    ("Costela suína", "Proteína", 3, "kg", em_dias(7), 27.00, 2),
    ("Bacon", "Proteína", 2, "kg", em_dias(18), 32.00, 3),             # abaixo do mínimo
    ("Camarão", "Proteína", 1.5, "kg", em_dias(2), 65.00, 3),          # abaixo do mínimo
    ("Ovos", "Proteína", 120, "un", em_dias(20), 0.80, 60),
    # --- Estoque Seco ---
    ("Arroz branco", "Estoque Seco", 20, "kg", em_dias(120), 6.50, 10),
    ("Arroz integral", "Estoque Seco", 8, "kg", em_dias(100), 9.00, 5),
    ("Feijão carioca", "Estoque Seco", 15, "kg", em_dias(90), 9.00, 10),
    ("Lentilha", "Estoque Seco", 4, "kg", em_dias(80), 14.00, 3),
    ("Macarrão espaguete", "Estoque Seco", 10, "kg", em_dias(60), 8.50, 6),
    ("Farinha de mandioca", "Estoque Seco", 5, "kg", em_dias(45), 8.00, 3),
    ("Óleo de soja", "Estoque Seco", 12, "L", em_dias(200), 9.50, 8),       # volume
    ("Molho de tomate", "Estoque Seco", 6, "L", em_dias(50), 12.00, 4),     # volume
    ("Sal", "Estoque Seco", 5, "kg", em_dias(365), 2.50, 2),
    ("Açúcar", "Estoque Seco", 8, "kg", em_dias(200), 5.00, 3),
    # --- Perecíveis ---
    ("Batata", "Perecível", 10, "kg", em_dias(6), 4.50, 8),
    ("Tomate", "Perecível", 4, "kg", em_dias(3), 6.50, 5),            # abaixo do mínimo
    ("Cebola", "Perecível", 6, "kg", em_dias(15), 4.00, 4),
    ("Alface", "Perecível", 2, "kg", em_dias(2), 5.50, 3),            # abaixo do mínimo
    ("Cenoura", "Perecível", 5, "kg", em_dias(10), 5.00, 3),
    ("Brócolis", "Perecível", 3, "kg", em_dias(4), 9.00, 4),          # abaixo do mínimo
    ("Pimentão", "Perecível", 3, "kg", em_dias(5), 8.00, 2),
    ("Leite", "Perecível", 10, "L", em_dias(5), 6.00, 6),            # volume
    ("Manteiga", "Perecível", 2, "kg", em_dias(30), 45.00, 3),       # abaixo do mínimo
    ("Requeijão", "Perecível", 2, "kg", em_dias(12), 38.00, 1),
    ("Queijo mussarela", "Perecível", 0, "kg", em_dias(8), 55.00, 2),  # SEM estoque (qtd 0)
]

id_por_nome = {}
preco_por_nome = {}
for nome, categoria, qtd, un, val, preco, minimo in insumos:
    cur = conn.execute(
        "INSERT INTO insumos (nome, categoria, quantidade, unidade, validade, preco_unitario, estoque_minimo) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (nome, categoria, qtd, un, val, preco, minimo),
    )
    id_por_nome[nome] = cur.lastrowid
    preco_por_nome[nome] = preco

# --- Receitas + ingredientes ----------------------------------------------
# Cada ingrediente: (nome do insumo, quantidade, unidade).
# A unidade pode diferir da do estoque desde que seja da mesma grandeza
# (ex.: Tomate é estocado em kg, mas a bolonhesa pede 100 g -> o sistema converte).
receitas = [
    # (nome, preço de venda, [ingredientes])
    ("Tilápia grelhada com arroz", 22.00, [
        ("Filé de tilápia", 250, "g"), ("Arroz branco", 200, "g"),
    ]),
    ("Frango grelhado com arroz e feijão", 20.00, [
        ("Peito de frango", 0.3, "kg"), ("Arroz branco", 200, "g"), ("Feijão carioca", 150, "g"),
    ]),
    ("Strogonoff de carne", 24.00, [
        ("Carne moída", 0.25, "kg"), ("Arroz branco", 0.2, "kg"),
        ("Molho de tomate", 80, "mL"), ("Requeijão", 40, "g"),
    ]),
    ("Macarrão à bolonhesa", 21.00, [
        ("Macarrão espaguete", 150, "g"), ("Carne moída", 0.2, "kg"), ("Molho de tomate", 150, "mL"),
    ]),
    ("Marmita de linguiça", 19.00, [
        ("Linguiça toscana", 0.2, "kg"), ("Arroz branco", 0.2, "kg"), ("Feijão carioca", 0.15, "kg"),
    ]),
    ("Salada da casa", 12.00, [
        ("Alface", 100, "g"), ("Tomate", 100, "g"), ("Cenoura", 50, "g"),
    ]),
    ("Feijoada simples", 26.00, [
        ("Feijão carioca", 0.3, "kg"), ("Costela suína", 0.2, "kg"),
        ("Linguiça toscana", 0.1, "kg"), ("Farinha de mandioca", 50, "g"),
    ]),
    ("Omelete recheada", 14.00, [
        ("Ovos", 3, "un"), ("Tomate", 50, "g"), ("Cebola", 30, "g"),
    ]),
    ("Bife acebolado com arroz", 23.00, [
        ("Bife de patinho", 0.25, "kg"), ("Cebola", 50, "g"), ("Arroz branco", 0.2, "kg"),
    ]),
    ("Frango xadrez", 22.00, [
        ("Peito de frango", 0.25, "kg"), ("Pimentão", 60, "g"),
        ("Cebola", 40, "g"), ("Arroz branco", 0.2, "kg"),
    ]),
    ("Macarrão alho e óleo", 16.00, [
        ("Macarrão espaguete", 150, "g"), ("Óleo de soja", 30, "mL"),
    ]),
    ("Sopa de legumes", 15.00, [
        ("Batata", 150, "g"), ("Cenoura", 100, "g"), ("Brócolis", 80, "g"),
    ]),
    ("Camarão na chapa", 32.00, [
        ("Camarão", 0.2, "kg"), ("Manteiga", 20, "g"), ("Arroz branco", 0.2, "kg"),
    ]),
    ("Lentilha com bacon", 20.00, [
        ("Lentilha", 0.2, "kg"), ("Bacon", 80, "g"), ("Cebola", 40, "g"),
    ]),
    ("Purê de batata", 13.00, [
        ("Batata", 0.3, "kg"), ("Leite", 100, "mL"), ("Manteiga", 20, "g"),
    ]),
    ("Coxa de frango assada", 19.00, [
        ("Coxa de frango", 0.3, "kg"), ("Batata", 150, "g"), ("Cebola", 40, "g"),
    ]),
    ("Costela na panela", 27.00, [
        ("Costela suína", 0.3, "kg"), ("Batata", 150, "g"), ("Cebola", 50, "g"),
    ]),
    ("Escondidinho de carne", 22.00, [
        ("Carne moída", 0.2, "kg"), ("Batata", 0.3, "kg"), ("Requeijão", 40, "g"),
    ]),
    ("Risoto de camarão", 30.00, [
        ("Camarão", 0.15, "kg"), ("Arroz branco", 0.2, "kg"),
        ("Manteiga", 20, "g"), ("Cebola", 30, "g"),
    ]),
    ("Frango à parmegiana", 25.00, [
        ("Peito de frango", 0.25, "kg"), ("Molho de tomate", 100, "mL"), ("Queijo mussarela", 60, "g"),
    ]),
    ("Sopa de lentilha", 16.00, [
        ("Lentilha", 0.2, "kg"), ("Cenoura", 80, "g"), ("Cebola", 40, "g"),
    ]),
    ("Bife à milanesa", 24.00, [
        ("Bife de patinho", 0.25, "kg"), ("Ovos", 1, "un"),
        ("Farinha de mandioca", 50, "g"), ("Arroz branco", 0.2, "kg"),
    ]),
    ("Arroz integral com legumes", 17.00, [
        ("Arroz integral", 0.2, "kg"), ("Cenoura", 80, "g"),
        ("Brócolis", 80, "g"), ("Pimentão", 40, "g"),
    ]),
    ("Caldo verde", 16.00, [
        ("Batata", 0.2, "kg"), ("Linguiça toscana", 0.1, "kg"), ("Cebola", 30, "g"),
    ]),
    ("Sanduíche de queijo", 10.00, [  # não deve ser sugerido: queijo com estoque 0
        ("Queijo mussarela", 80, "g"),
    ]),
]

id_receita = {}
for nome, preco_venda, ingredientes in receitas:
    cur = conn.execute("INSERT INTO receitas (nome, preco_venda) VALUES (?, ?)", (nome, preco_venda))
    id_receita[nome] = cur.lastrowid
    for insumo_nome, qtd, unidade in ingredientes:
        conn.execute(
            "INSERT INTO ingredientes_receita (receita_id, insumo_id, quantidade_necessaria, unidade) VALUES (?, ?, ?, ?)",
            (cur.lastrowid, id_por_nome[insumo_nome], qtd, unidade),
        )

# --- Histórico (cerca de 3 semanas) ----------------------------------------
# (receita, dias atrás). Pratos servidos nos últimos 5 dias ficam BLOQUEADOS
# na sugestão de hoje (janela padrão = 5). Os mais antigos voltam a aparecer.
historico = [
    ("Frango grelhado com arroz e feijão", -1),
    ("Frango grelhado com arroz e feijão", -7),
    ("Frango grelhado com arroz e feijão", -14),
    ("Frango grelhado com arroz e feijão", -21),
    ("Macarrão à bolonhesa", -3),
    ("Macarrão à bolonhesa", -10),
    ("Macarrão à bolonhesa", -17),
    ("Macarrão à bolonhesa", -24),
    ("Strogonoff de carne", -2),
    ("Strogonoff de carne", -9),
    ("Strogonoff de carne", -16),
    ("Tilápia grelhada com arroz", -6),
    ("Tilápia grelhada com arroz", -13),
    ("Tilápia grelhada com arroz", -20),
    ("Feijoada simples", -4),
    ("Feijoada simples", -18),
    ("Bife acebolado com arroz", -11),
    ("Bife acebolado com arroz", -25),
    ("Sopa de legumes", -6),
    ("Sopa de legumes", -13),
    ("Marmita de linguiça", -8),
    ("Marmita de linguiça", -15),
    ("Omelete recheada", -9),
    ("Lentilha com bacon", -16),
    ("Frango xadrez", -12),
    ("Purê de batata", -7),
]
for nome, dias in historico:
    conn.execute(
        "INSERT INTO historico_cardapio (receita_id, data) VALUES (?, ?)",
        (id_receita[nome], em_dias(dias)),
    )

# --- Desperdício (perdas recentes) -----------------------------------------
# (insumo, quantidade na unidade do estoque, motivo, dias atrás).
perdas = [
    ("Tomate", 1.0, "Estragado", -2),
    ("Alface", 0.5, "Vencido", -3),
    ("Leite", 0.5, "Vencido", -5),
    ("Brócolis", 0.4, "Estragado", -1),
    ("Peito de frango", 0.3, "Vencido", -6),
]
for nome, qtd, motivo, dias in perdas:
    valor = round(qtd * preco_por_nome[nome], 2)  # qtd já na unidade do estoque
    insumo = next(i for i in insumos if i[0] == nome)
    unidade = insumo[3]
    conn.execute(
        """INSERT INTO desperdicio
           (insumo_id, insumo_nome, quantidade, unidade, motivo, valor_perdido, data)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (id_por_nome[nome], nome, qtd, unidade, motivo, valor, em_dias(dias)),
    )

conn.commit()

print("Seed concluído:")
print(f"  {len(insumos)} insumos")
print(f"  {len(receitas)} receitas")
print(f"  {len(historico)} registros de histórico")
print(f"  {len(perdas)} registros de desperdício")
