# Dom Grill — Gestão de Estoque e Cardápio

Sistema web para um restaurante de marmitas (Taquari/RS). Resolve três dores:
controlar validade do estoque, evitar repetição de pratos e decidir o cardápio do
dia com base no que está disponível — em vez do caderno de papel e da memória.

## Stack

- **Backend:** Python + Flask
- **Banco:** SQLite via módulo `sqlite3` da biblioteca padrão (sem dependências externas/compilação)
- **Frontend:** React + Tailwind CSS (sem build step — Babel compila no navegador), mobile-first

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate  # ambiente virtual (opcional)
pip install -r requirements.txt                     # instala o Flask
python backend/seed.py                              # popula o banco com dados de exemplo
python backend/app.py                               # sobe o servidor
```

> No macOS o interpretador costuma ser `python3` (não há `python`). Depois de
> ativar o venv com `source .venv/bin/activate`, o comando `python` passa a
> funcionar dentro dele.

Depois abra **http://localhost:3001**. (A porta pode ser trocada via variável `PORT`.)

## Estrutura

```
backend/
  db.py              # conexão SQLite + criação das 4 tabelas
  helpers.py         # cálculo de dias de validade e semáforo
  seed.py            # dados de exemplo (restaurante de marmitas)
  app.py             # Flask: monta a API e serve o frontend
  routes/
    insumos.py       # CRUD de insumos (F1)
    receitas.py      # CRUD de receitas + ingredientes (F2)
    historico.py     # registro de pratos servidos (F4)
    sugestao.py      # motor de sugestão do dia (F3)
frontend/
  index.html         # carrega React/Tailwind/Babel
  app.jsx            # 3 telas + componentes
```

## Banco de dados

| Tabela | Papel |
|---|---|
| `insumos` | itens do estoque (nome, categoria, quantidade, unidade, validade) |
| `receitas` | pratos do cardápio |
| `ingredientes_receita` | ligação N:N: qual insumo e quanto cada receita usa |
| `historico_cardapio` | qual prato foi servido em qual data |

## Regras de negócio implementadas

- **Semáforo (F1):** 🟢 > 5 dias · 🟡 3–5 dias · 🔴 < 3 dias.
- **Disponibilidade:** um prato só é sugerido se *todos* os ingredientes existem na
  quantidade necessária. Insumo com quantidade 0 não conta.
- **Prioridade (F3):** soma dos dias até o vencimento dos ingredientes usados — quanto
  menor a soma, mais perto de vencer, maior a prioridade na lista.
- **Não repetição (F4):** pratos servidos nos últimos *N* dias (padrão 5, configurável
  na tela "Hoje") não aparecem na sugestão.
- **Alertas (F5):** banner no topo lista insumos vencendo em até 3 dias.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET/POST/PUT/DELETE | `/api/insumos` | CRUD de estoque (filtro `?categoria=`) |
| GET/POST/DELETE | `/api/receitas` | CRUD de receitas |
| GET/POST | `/api/historico` | histórico de cardápio |
| GET | `/api/sugestao?janela=5` | sugestão do dia |
| GET | `/api/alertas` | insumos vencendo em ≤ 3 dias |

## Fora do escopo (MVP)

Sem login, relatórios financeiros, integração com fornecedores, modo offline ou
múltiplos usuários — conforme combinado.
