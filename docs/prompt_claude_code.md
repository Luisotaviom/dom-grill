# Prompt para Claude Code — Sistema de Gestão de Estoque e Cardápio
## Dom Grill, Taquari/RS

---

## Contexto do projeto

Estou desenvolvendo um sistema web para um restaurante pequeno chamado Dom Grill.
A proprietária (Valéria) hoje controla o estoque em caderno de papel e decide o cardápio
do dia com base na proteína disponível no freezer, sem nenhum sistema digital.

Os três problemas principais que o sistema resolve:
1. Produtos vencendo sem alerta
2. Repetição de pratos por falta de histórico
3. Decisão do cardápio dependendo da memória de quem está na cozinha

---

## O que o sistema precisa fazer (MVP)

### Funcionalidades obrigatórias:

**F1 — Cadastro de insumos**
- Adicionar insumo com: nome, categoria (Proteína / Estoque Seco / Perecível), quantidade e data de validade
- Listar todos os insumos com indicador visual de status:
  - 🟢 Verde: validade ok (mais de 5 dias)
  - 🟡 Amarelo: atenção (3 a 5 dias)
  - 🔴 Vermelho: crítico (menos de 3 dias)

**F2 — Cadastro de receitas**
- Criar receita com nome do prato e lista de ingredientes (insumo + quantidade necessária)

**F3 — Sugestão de cardápio do dia**
- Gerar automaticamente a lista de pratos possíveis com base no estoque atual
- Só sugerir pratos cujos ingredientes estão todos disponíveis na quantidade necessária
- Ordenar a sugestão priorizando os pratos que usam insumos com vencimento mais próximo
- Não sugerir pratos que já foram servidos dentro de uma janela de N dias (configurável, padrão: 5 dias)

**F4 — Histórico de cardápio**
- Registrar qual prato foi servido e em qual data
- Usar esse histórico para bloquear repetições na sugestão

**F5 — Alertas**
- Na tela principal, exibir alertas para insumos com vencimento em até 3 dias

---

## Stack sugerida

- **Frontend:** React + Tailwind CSS
- **Backend:** Node.js com Express
- **Banco de dados:** SQLite (simples, sem necessidade de servidor externo)
- **Mobile-first:** interface responsiva, pensada para uso no celular

Se preferir uma stack diferente que faça mais sentido para o escopo, pode sugerir.

---

## Telas principais (3 telas do MVP)

### Tela 1 — Estoque
- Lista de insumos com semáforo de validade
- Botão para adicionar novo insumo
- Filtro por categoria

### Tela 2 — Sugestão do dia
- Botão central: "O que servir hoje?"
- Exibe lista de pratos sugeridos ordenados por prioridade de vencimento
- Botão "Marcar como servido" em cada prato (registra no histórico)

### Tela 3 — Receitas e histórico
- Cadastro e listagem de receitas com ingredientes
- Histórico dos últimos dias de cardápio

---

## Regras de negócio importantes

- Um prato só aparece na sugestão se TODOS os seus ingredientes estão disponíveis no estoque
- A prioridade da sugestão é calculada pela soma das datas de vencimento dos ingredientes usados (menor soma = maior prioridade)
- A janela de não repetição é configurável (padrão 5 dias)
- Um insumo com quantidade zero não está disponível, mesmo que esteja cadastrado

---

## O que NÃO precisa ter no MVP

- Login / autenticação
- Relatórios financeiros
- Integração com fornecedores
- Modo offline
- Múltiplos usuários

---

## Como quero que seja implementado

1. Comece pelo banco de dados — modele as tabelas (insumos, receitas, ingredientes_receita, historico_cardapio)
2. Depois implemente as rotas da API (CRUD de insumos, receitas e histórico + rota de sugestão)
3. Por último o frontend com as 3 telas
4. Me mostre o resultado funcionando com alguns dados de exemplo (insumos e receitas do contexto de um restaurante de marmitas)

Mantenha o código simples e legível — é um projeto acadêmico mas com uso real previsto.
