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
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      nome          TEXT    NOT NULL,
      categoria     TEXT    NOT NULL CHECK (categoria IN ('Proteína', 'Estoque Seco', 'Perecível')),
      quantidade    REAL    NOT NULL DEFAULT 0,
      unidade       TEXT    NOT NULL DEFAULT 'un',
      validade      TEXT    NOT NULL  -- data ISO (YYYY-MM-DD)
    );

    CREATE TABLE IF NOT EXISTS receitas (
      id     INTEGER PRIMARY KEY AUTOINCREMENT,
      nome   TEXT    NOT NULL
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
    """
)

# Migração idempotente: bancos criados antes da coluna `unidade` recebem-na aqui.
cols_ingrediente = conn.execute("PRAGMA table_info(ingredientes_receita)").fetchall()
if not any(c["name"] == "unidade" for c in cols_ingrediente):
    conn.execute(
        "ALTER TABLE ingredientes_receita ADD COLUMN unidade TEXT NOT NULL DEFAULT 'un'"
    )

conn.commit()
