"""
Camada de banco de dados — Dom Grill

Usa o módulo `sqlite3` da biblioteca padrão do Python (sem dependências externas).
O esquema é criado na primeira execução, então não há passo de migração manual.

Tabelas:
    - insumos               -> o que existe no estoque (proteínas, secos, perecíveis)
    - receitas              -> os pratos do cardápio
    - ingredientes_receita  -> ligação N:N: qual insumo e quanto cada receita usa
    - historico_cardapio    -> qual prato foi servido em qual data
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "domgrill.db"


def _dict_factory(cursor, row):
    """Faz cada linha vir como dict (serializável em JSON e desempacotável com **)."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


# check_same_thread=False permite o uso pelo servidor de desenvolvimento do Flask.
conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
conn.row_factory = _dict_factory

# Garante integridade referencial (deletar uma receita remove seus ingredientes).
conn.execute("PRAGMA foreign_keys = ON;")

conn.executescript(
    """
    CREATE TABLE IF NOT EXISTS insumos (
      id             INTEGER PRIMARY KEY AUTOINCREMENT,
      nome           TEXT    NOT NULL,
      categoria      TEXT    NOT NULL CHECK (categoria IN ('Proteína', 'Estoque Seco', 'Perecível')),
      quantidade     REAL    NOT NULL DEFAULT 0,
      unidade        TEXT    NOT NULL DEFAULT 'un',
      validade       TEXT    NOT NULL,  -- data ISO (YYYY-MM-DD)
      estoque_minimo REAL    NOT NULL DEFAULT 0  -- quantidade mínima desejada em estoque
    );

    CREATE TABLE IF NOT EXISTS receitas (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      nome        TEXT    NOT NULL,
      preco_venda REAL    NOT NULL DEFAULT 0  -- preço de venda do prato (R$)
    );

    CREATE TABLE IF NOT EXISTS ingredientes_receita (
      id                  INTEGER PRIMARY KEY AUTOINCREMENT,
      receita_id          INTEGER NOT NULL,
      insumo_id           INTEGER NOT NULL,
      quantidade_necessaria REAL  NOT NULL,
      unidade             TEXT    NOT NULL DEFAULT 'un',  -- unidade da quantidade pedida pela receita
      FOREIGN KEY (receita_id) REFERENCES receitas(id) ON DELETE CASCADE,
      FOREIGN KEY (insumo_id)  REFERENCES insumos(id)  ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS historico_cardapio (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      receita_id  INTEGER NOT NULL,
      data        TEXT    NOT NULL,  -- data ISO (YYYY-MM-DD) em que o prato foi servido
      FOREIGN KEY (receita_id) REFERENCES receitas(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS desperdicio (
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      insumo_id     INTEGER NOT NULL,
      insumo_nome   TEXT    NOT NULL,  -- guardado mesmo se o insumo for removido depois
      quantidade    REAL    NOT NULL,
      unidade       TEXT    NOT NULL,
      motivo        TEXT    NOT NULL DEFAULT 'Vencido',
      valor_perdido REAL    NOT NULL DEFAULT 0,  -- R$ no momento do registro
      data          TEXT    NOT NULL  -- data ISO (YYYY-MM-DD)
    );
    """
)

# Migração idempotente: bancos criados antes da coluna `unidade` recebem-na aqui.
cols_ingrediente = conn.execute("PRAGMA table_info(ingredientes_receita)").fetchall()
if not any(c["name"] == "unidade" for c in cols_ingrediente):
    conn.execute(
        "ALTER TABLE ingredientes_receita ADD COLUMN unidade TEXT NOT NULL DEFAULT 'un'"
    )

# Migração idempotente: adiciona preco_unitario se ainda não existir.
cols_insumo = conn.execute("PRAGMA table_info(insumos)").fetchall()
if not any(c["name"] == "preco_unitario" for c in cols_insumo):
    conn.execute("ALTER TABLE insumos ADD COLUMN preco_unitario REAL DEFAULT 0")

# Migração idempotente: adiciona estoque_minimo em insumos se ainda não existir.
if not any(c["name"] == "estoque_minimo" for c in cols_insumo):
    conn.execute("ALTER TABLE insumos ADD COLUMN estoque_minimo REAL NOT NULL DEFAULT 0")

# Migração idempotente: adiciona preco_venda em receitas se ainda não existir.
cols_receita = conn.execute("PRAGMA table_info(receitas)").fetchall()
if not any(c["name"] == "preco_venda" for c in cols_receita):
    conn.execute("ALTER TABLE receitas ADD COLUMN preco_venda REAL NOT NULL DEFAULT 0")

conn.commit()
