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
    DELETE FROM receitas;
    DELETE FROM insumos;
    DELETE FROM sqlite_sequence;
    """
)

# --- Insumos ---------------------------------------------------------------
insumos = [
    # Proteínas
    ("Peito de frango", "Proteína", 8, "kg", em_dias(2)),    # vermelho (urgente)
    ("Filé de tilápia", "Proteína", 3, "kg", em_dias(1)),    # vermelho (mais urgente)
    ("Carne moída", "Proteína", 5, "kg", em_dias(4)),        # amarelo
    ("Linguiça toscana", "Proteína", 4, "kg", em_dias(12)),  # verde
    # Estoque Seco
    ("Arroz branco", "Estoque Seco", 20, "kg", em_dias(120)),
    ("Feijão carioca", "Estoque Seco", 15, "kg", em_dias(90)),
    ("Macarrão espaguete", "Estoque Seco", 10, "kg", em_dias(60)),
    ("Farinha de mandioca", "Estoque Seco", 5, "kg", em_dias(45)),
    # Perecíveis
    ("Batata", "Perecível", 10, "kg", em_dias(6)),   # verde
    ("Tomate", "Perecível", 4, "kg", em_dias(3)),    # amarelo
    ("Cebola", "Perecível", 6, "kg", em_dias(15)),
    ("Alface", "Perecível", 2, "kg", em_dias(2)),    # vermelho
    ("Queijo mussarela", "Perecível", 0, "kg", em_dias(8)),  # SEM estoque (qtd 0)
]

id_por_nome = {}
for nome, categoria, qtd, un, val in insumos:
    cur = conn.execute(
        "INSERT INTO insumos (nome, categoria, quantidade, unidade, validade) VALUES (?, ?, ?, ?, ?)",
        (nome, categoria, qtd, un, val),
    )
    id_por_nome[nome] = cur.lastrowid

# --- Receitas + ingredientes ----------------------------------------------
# Cada ingrediente: (nome do insumo, quantidade, unidade).
# A unidade pode diferir da do estoque desde que seja da mesma grandeza
# (ex.: Tomate é estocado em kg, mas a bolonhesa pede 100 g -> o sistema converte).
receitas = [
    ("Tilápia grelhada com arroz", [
        ("Filé de tilápia", 250, "g"), ("Arroz branco", 200, "g"),
    ]),
    ("Frango grelhado com arroz e feijão", [
        ("Peito de frango", 0.3, "kg"), ("Arroz branco", 200, "g"), ("Feijão carioca", 150, "g"),
    ]),
    ("Strogonoff de carne", [
        ("Carne moída", 0.25, "kg"), ("Arroz branco", 0.2, "kg"), ("Batata", 100, "g"),
    ]),
    ("Macarrão à bolonhesa", [
        ("Macarrão espaguete", 150, "g"), ("Carne moída", 0.2, "kg"), ("Tomate", 100, "g"),
    ]),
    ("Marmita de linguiça", [
        ("Linguiça toscana", 0.2, "kg"), ("Arroz branco", 0.2, "kg"), ("Feijão carioca", 0.15, "kg"),
    ]),
    ("Salada da casa", [
        ("Alface", 100, "g"), ("Tomate", 100, "g"),
    ]),
    ("Sanduíche de queijo", [  # não deve ser sugerido: queijo com estoque 0
        ("Queijo mussarela", 80, "g"),
    ]),
]

id_receita = {}
for nome, ingredientes in receitas:
    cur = conn.execute("INSERT INTO receitas (nome) VALUES (?)", (nome,))
    id_receita[nome] = cur.lastrowid
    for insumo_nome, qtd, unidade in ingredientes:
        conn.execute(
            "INSERT INTO ingredientes_receita (receita_id, insumo_id, quantidade_necessaria, unidade) VALUES (?, ?, ?, ?)",
            (cur.lastrowid, id_por_nome[insumo_nome], qtd, unidade),
        )

# --- Histórico (alguns dias) -----------------------------------------------
# "Strogonoff" foi servido há 2 dias -> deve ficar BLOQUEADO na sugestão de hoje.
conn.execute(
    "INSERT INTO historico_cardapio (receita_id, data) VALUES (?, ?)",
    (id_receita["Strogonoff de carne"], em_dias(-2)),
)
conn.execute(
    "INSERT INTO historico_cardapio (receita_id, data) VALUES (?, ?)",
    (id_receita["Marmita de linguiça"], em_dias(-8)),  # fora da janela -> liberado
)

conn.commit()

print("Seed concluído:")
print(f"  {len(insumos)} insumos")
print(f"  {len(receitas)} receitas")
print("  2 registros de histórico")
