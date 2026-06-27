/**
 * Dom Grill — frontend (React + Tailwind).
 *
 * App de página única com 3 telas (Estoque, Sugestão, Receitas & Histórico),
 * pensado para uso no celular. Sem build step: o Babel compila este JSX no
 * navegador. A API mora no mesmo servidor, em /api/*.
 */

const { useState, useEffect, useCallback } = React;

// ---------------------------------------------------------------------------
// Helpers de API
// ---------------------------------------------------------------------------
async function api(caminho, opcoes = {}) {
  const resp = await fetch(`/api${caminho}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opcoes,
  });
  if (resp.status === 204) return null;
  const dados = await resp.json();
  if (!resp.ok) throw new Error(dados.erro || 'Erro na requisição');
  return dados;
}

const CATEGORIAS = ['Proteína', 'Estoque Seco', 'Perecível'];

// Unidades agrupadas por grandeza (espelha o backend em helpers.js).
const UNIDADES = {
  mg: 'massa', g: 'massa', kg: 'massa',
  mL: 'volume', L: 'volume',
  un: 'contagem',
};
const dimensaoDe = (u) => UNIDADES[u];
/** Unidades da mesma grandeza de `unidade` (ex.: kg -> [mg, g, kg]). */
const unidadesCompativeis = (unidade) =>
  Object.keys(UNIDADES).filter((u) => UNIDADES[u] === dimensaoDe(unidade));

// Cores e rótulos do semáforo de validade.
const SEMAFORO = {
  verde:    { cor: 'bg-green-500',  texto: 'text-green-700',  rotulo: 'OK' },
  amarelo:  { cor: 'bg-yellow-400', texto: 'text-yellow-700', rotulo: 'Atenção' },
  vermelho: { cor: 'bg-red-500',    texto: 'text-red-700',    rotulo: 'Crítico' },
};

function textoDias(dias) {
  if (dias < 0) return `vencido há ${Math.abs(dias)} d`;
  if (dias === 0) return 'vence hoje';
  if (dias === 1) return 'vence amanhã';
  return `vence em ${dias} d`;
}

// Mesma regra do backend (helpers.status_validade), para colorir no front.
function statusDias(dias) {
  if (dias < 3) return 'vermelho';
  if (dias <= 5) return 'amarelo';
  return 'verde';
}

// Selo de urgência para a sugestão, conforme o ingrediente mais perto de vencer.
function urgencia(dias) {
  if (dias <= 1) return {
    rotulo: '🔥 Use hoje', borda: 'border-red-500',
    selo: 'bg-red-100 text-red-700',
  };
  if (dias <= 3) return {
    rotulo: 'Vence em breve', borda: 'border-yellow-400',
    selo: 'bg-yellow-100 text-yellow-700',
  };
  return { rotulo: null, borda: 'border-transparent', selo: '' };
}

// ---------------------------------------------------------------------------
// Componentes pequenos
// ---------------------------------------------------------------------------
function Semaforo({ status }) {
  const s = SEMAFORO[status];
  return <span className={`inline-block w-3 h-3 rounded-full ${s.cor}`} title={s.rotulo} />;
}

function Cabecalho() {
  return (
    <header className="bg-orange-600 text-white px-4 py-3 shadow sticky top-0 z-10">
      <h1 className="text-lg font-bold leading-tight">Dom Grill</h1>
      <p className="text-xs text-orange-100">Estoque &amp; cardápio do dia · Taquari/RS</p>
    </header>
  );
}

// ---------------------------------------------------------------------------
// Tela 1 — Estoque
// ---------------------------------------------------------------------------
function TelaEstoque() {
  const [insumos, setInsumos] = useState([]);
  const [filtro, setFiltro] = useState('Todos');
  const [mostrarForm, setMostrarForm] = useState(false);
  const [insumoEditando, setInsumoEditando] = useState(null);
  const [insumoPerda, setInsumoPerda] = useState(null);

  const carregar = useCallback(async () => {
    const q = filtro === 'Todos' ? '' : `?categoria=${encodeURIComponent(filtro)}`;
    setInsumos(await api(`/insumos${q}`));
  }, [filtro]);

  useEffect(() => { carregar(); }, [carregar]);

  async function remover(id) {
    if (!confirm('Remover este insumo?')) return;
    await api(`/insumos/${id}`, { method: 'DELETE' });
    carregar();
  }

  return (
    <div className="p-4 space-y-4">
      <BannerAlertas />
      <BannerEstoqueBaixo />
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold">Estoque</h2>
        <button
          onClick={() => setMostrarForm(true)}
          className="bg-orange-600 text-white text-sm font-semibold px-3 py-2 rounded-lg shadow active:scale-95">
          + Novo insumo
        </button>
      </div>

      {/* Filtro por categoria */}
      <div className="flex gap-2 flex-wrap">
        {['Todos', ...CATEGORIAS].map((c) => (
          <button
            key={c}
            onClick={() => setFiltro(c)}
            className={`px-3 py-1 rounded-full text-sm border ${
              filtro === c ? 'bg-stone-800 text-white border-stone-800' : 'bg-white border-stone-300'
            }`}>
            {c}
          </button>
        ))}
      </div>

      {/* Lista */}
      <ul className="space-y-2">
        {insumos.map((i) => (
          <li key={i.id} className="bg-white rounded-xl shadow-sm p-3 flex items-center gap-3">
            <Semaforo status={i.status} />
            <div className="flex-1 min-w-0">
              <p className="font-semibold truncate">
                {i.nome}
                {i.abaixo_minimo && (
                  <span className="ml-2 text-xs font-semibold bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full align-middle">
                    estoque baixo
                  </span>
                )}
              </p>
              <p className="text-xs text-stone-500">
                {i.categoria} · {i.quantidade} {i.unidade}
                {i.estoque_minimo > 0 && ` · mín. ${i.estoque_minimo} ${i.unidade}`}
                {i.preco_unitario > 0 && ` · R$ ${i.preco_unitario.toFixed(2)}/${i.unidade}`}
              </p>
            </div>
            <div className="text-right shrink-0">
              <p className={`text-xs font-medium ${SEMAFORO[i.status].texto}`}>{textoDias(i.dias_validade)}</p>
              <div className="flex gap-2 justify-end mt-0.5">
                <button onClick={() => setInsumoEditando(i)} className="text-xs text-blue-500 hover:text-blue-700">
                  editar
                </button>
                <button onClick={() => setInsumoPerda(i)} className="text-xs text-amber-600 hover:text-amber-800">
                  perda
                </button>
                <button onClick={() => remover(i.id)} className="text-xs text-stone-400 hover:text-red-500">
                  remover
                </button>
              </div>
            </div>
          </li>
        ))}
        {insumos.length === 0 && <p className="text-sm text-stone-500">Nenhum insumo nesta categoria.</p>}
      </ul>

      {mostrarForm && (
        <FormInsumo
          onFechar={() => setMostrarForm(false)}
          onSalvo={() => { setMostrarForm(false); carregar(); }}
        />
      )}
      {insumoEditando && (
        <FormInsumo
          insumo={insumoEditando}
          onFechar={() => setInsumoEditando(null)}
          onSalvo={() => { setInsumoEditando(null); carregar(); }}
        />
      )}
      {insumoPerda && (
        <FormPerda
          insumo={insumoPerda}
          onFechar={() => setInsumoPerda(null)}
          onSalvo={() => { setInsumoPerda(null); carregar(); }}
        />
      )}
    </div>
  );
}

function FormPerda({ insumo, onFechar, onSalvo }) {
  const [quantidade, setQuantidade] = useState('');
  const [motivo, setMotivo] = useState('Vencido');
  const MOTIVOS = ['Vencido', 'Estragado', 'Quebra/sobra', 'Outro'];

  async function salvar(e) {
    e.preventDefault();
    await api('/desperdicio', {
      method: 'POST',
      body: JSON.stringify({
        insumo_id: insumo.id,
        quantidade: Number(quantidade),
        unidade: insumo.unidade,
        motivo,
      }),
    });
    onSalvo();
  }

  return (
    <Modal titulo={`Registrar perda — ${insumo.nome}`} onFechar={onFechar}>
      <form onSubmit={salvar} className="space-y-3">
        <p className="text-xs text-stone-500">
          Em estoque: {insumo.quantidade} {insumo.unidade}. A quantidade perdida sai do estoque.
        </p>
        <Campo label={`Quantidade perdida (${insumo.unidade})`}>
          <input
            type="number" step="0.01" min="0" max={insumo.quantidade} required
            value={quantidade} onChange={(e) => setQuantidade(e.target.value)}
            className="input" placeholder="0,00" />
        </Campo>
        <Campo label="Motivo">
          <select value={motivo} onChange={(e) => setMotivo(e.target.value)} className="input">
            {MOTIVOS.map((m) => <option key={m}>{m}</option>)}
          </select>
        </Campo>
        <button className="w-full bg-amber-600 text-white font-semibold py-2 rounded-lg">
          Registrar perda
        </button>
      </form>
    </Modal>
  );
}

function FormInsumo({ insumo, onFechar, onSalvo }) {
  const editando = Boolean(insumo);
  const [form, setForm] = useState(
    insumo
      ? { nome: insumo.nome, categoria: insumo.categoria, quantidade: insumo.quantidade, unidade: insumo.unidade, validade: insumo.validade, preco_unitario: insumo.preco_unitario || '', estoque_minimo: insumo.estoque_minimo || '' }
      : { nome: '', categoria: 'Proteína', quantidade: '', unidade: 'kg', validade: '', preco_unitario: '', estoque_minimo: '' }
  );
  const set = (campo) => (e) => setForm({ ...form, [campo]: e.target.value });

  async function salvar(e) {
    e.preventDefault();
    if (editando) {
      await api(`/insumos/${insumo.id}`, { method: 'PUT', body: JSON.stringify(form) });
    } else {
      await api('/insumos', { method: 'POST', body: JSON.stringify(form) });
    }
    onSalvo();
  }

  return (
    <Modal titulo={editando ? 'Editar insumo' : 'Novo insumo'} onFechar={onFechar}>
      <form onSubmit={salvar} className="space-y-3">
        <Campo label="Nome">
          <input required value={form.nome} onChange={set('nome')} className="input" placeholder="Ex.: Peito de frango" />
        </Campo>
        <Campo label="Categoria">
          <select value={form.categoria} onChange={set('categoria')} className="input">
            {CATEGORIAS.map((c) => <option key={c}>{c}</option>)}
          </select>
        </Campo>
        <div className="flex gap-3">
          <Campo label="Quantidade" className="flex-1">
            <input type="number" step="0.01" min="0" required value={form.quantidade} onChange={set('quantidade')} className="input" />
          </Campo>
          <Campo label="Unidade" className="w-28">
            <select value={form.unidade} onChange={set('unidade')} className="input">
              {Object.keys(UNIDADES).map((u) => <option key={u} value={u}>{u}</option>)}
            </select>
          </Campo>
        </div>
        <Campo label="Validade">
          <input type="date" required value={form.validade} onChange={set('validade')} className="input" />
        </Campo>
        <div className="flex gap-3">
          <Campo label={`Preço por ${form.unidade} (R$)`} className="flex-1">
            <input type="number" step="0.01" min="0" value={form.preco_unitario} onChange={set('preco_unitario')} className="input" placeholder="0,00" />
          </Campo>
          <Campo label={`Estoque mín. (${form.unidade})`} className="flex-1">
            <input type="number" step="0.01" min="0" value={form.estoque_minimo} onChange={set('estoque_minimo')} className="input" placeholder="0" />
          </Campo>
        </div>
        <button className="w-full bg-orange-600 text-white font-semibold py-2 rounded-lg">
          {editando ? 'Salvar alterações' : 'Salvar'}
        </button>
      </form>
    </Modal>
  );
}

// ---------------------------------------------------------------------------
// Tela 2 — Sugestão do dia
// ---------------------------------------------------------------------------
function TelaSugestao() {
  const [dados, setDados] = useState(null);
  const [janela, setJanela] = useState(5);
  const [carregando, setCarregando] = useState(false);

  async function buscar() {
    setCarregando(true);
    try {
      setDados(await api(`/sugestao?janela=${janela}`));
    } finally {
      setCarregando(false);
    }
  }

  async function marcarServido(receitaId) {
    try {
      await api('/historico', { method: 'POST', body: JSON.stringify({ receita_id: receitaId }) });
    } catch (err) {
      alert(err.message); // ex.: estoque insuficiente para algum ingrediente
      return;
    }
    buscar(); // o prato sai da lista (entra na janela de não repetição) e o estoque baixa
  }

  return (
    <div className="p-4 space-y-4">
      <h2 className="text-xl font-bold">Sugestão do dia</h2>

      <button
        onClick={buscar}
        className="w-full bg-orange-600 text-white text-lg font-bold py-4 rounded-2xl shadow active:scale-95">
        🍽️ O que servir hoje?
      </button>

      <label className="flex items-center gap-2 text-sm text-stone-600">
        Não repetir pratos dos últimos
        <input
          type="number" min="0" value={janela}
          onChange={(e) => setJanela(Number(e.target.value))}
          className="w-16 input py-1" />
        dias
      </label>

      {carregando && <p className="text-sm text-stone-500">Calculando…</p>}

      {dados && (
        <div className="space-y-3">
          <p className="text-sm text-stone-500">
            {dados.total} prato(s) possível(is) com o estoque atual, do mais urgente ao menos:
          </p>
          {dados.sugestoes.map((s, idx) => {
            const urg = urgencia(s.vencimento_mais_proximo);
            return (
            <div key={s.receita_id} className={`bg-white rounded-xl shadow-sm p-4 border-l-4 ${urg.borda}`}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-bold">
                    {idx === 0 && <span className="text-orange-600">⭐ </span>}
                    {s.nome}
                  </p>
                  {urg.rotulo && (
                    <span className={`inline-block mt-1 text-xs font-semibold px-2 py-0.5 rounded-full ${urg.selo}`}>
                      {urg.rotulo}
                    </span>
                  )}
                  <p className="text-xs text-stone-500 mt-1">
                    Ingrediente mais perto de vencer: {textoDias(s.vencimento_mais_proximo)}
                    {s.custo_total > 0 && ` · Custo: R$ ${s.custo_total.toFixed(2)}`}
                  </p>
                </div>
                <button
                  onClick={() => marcarServido(s.receita_id)}
                  className="shrink-0 bg-green-600 text-white text-xs font-semibold px-3 py-2 rounded-lg active:scale-95">
                  Marcar servido
                </button>
              </div>
              <ul className="mt-2 flex flex-wrap gap-1">
                {s.ingredientes.map((ing) => {
                  const c = SEMAFORO[statusDias(ing.dias_validade)];
                  return (
                    <li key={ing.nome} className={`text-xs rounded px-2 py-0.5 ${c.texto} bg-stone-100`}>
                      {ing.nome} ({ing.necessario} {ing.unidade}) · {textoDias(ing.dias_validade)}
                    </li>
                  );
                })}
              </ul>
            </div>
            );
          })}
          {dados.total === 0 && (
            <p className="text-sm text-stone-500">
              Nenhum prato disponível: faltam ingredientes ou todos foram servidos recentemente.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tela 3 — Receitas e histórico
// ---------------------------------------------------------------------------
function TelaReceitas() {
  const [receitas, setReceitas] = useState([]);
  const [insumos, setInsumos] = useState([]);
  const [historico, setHistorico] = useState([]);
  const [mostrarForm, setMostrarForm] = useState(false);
  const [receitaEditando, setReceitaEditando] = useState(null);

  const carregar = useCallback(async () => {
    const [r, i, h] = await Promise.all([api('/receitas'), api('/insumos'), api('/historico')]);
    setReceitas(r); setInsumos(i); setHistorico(h);
  }, []);

  useEffect(() => { carregar(); }, [carregar]);

  async function remover(id) {
    if (!confirm('Remover esta receita?')) return;
    await api(`/receitas/${id}`, { method: 'DELETE' });
    carregar();
  }

  return (
    <div className="p-4 space-y-6">
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-xl font-bold">Receitas</h2>
          <button
            onClick={() => setMostrarForm(true)}
            className="bg-orange-600 text-white text-sm font-semibold px-3 py-2 rounded-lg shadow active:scale-95">
            + Nova receita
          </button>
        </div>
        <ul className="space-y-2">
          {receitas.map((r) => (
            <li key={r.id} className="bg-white rounded-xl shadow-sm p-3">
              <div className="flex items-center justify-between">
                <p className="font-semibold">{r.nome}</p>
                <div className="flex gap-2 shrink-0">
                  <button onClick={() => setReceitaEditando(r)} className="text-xs text-blue-500 hover:text-blue-700">editar</button>
                  <button onClick={() => remover(r.id)} className="text-xs text-stone-400 hover:text-red-500">remover</button>
                </div>
              </div>
              {(r.custo_total > 0 || r.preco_venda > 0) && (
                <div className="flex flex-wrap gap-x-3 gap-y-0.5 text-xs mt-1">
                  {r.custo_total > 0 && <span className="text-stone-600">Custo: R$ {r.custo_total.toFixed(2)}</span>}
                  {r.preco_venda > 0 && <span className="text-stone-600">Venda: R$ {r.preco_venda.toFixed(2)}</span>}
                  {r.preco_venda > 0 && (
                    <span className={`font-medium ${r.margem >= 0 ? 'text-green-700' : 'text-red-600'}`}>
                      Lucro: R$ {r.margem.toFixed(2)} ({r.margem_pct.toFixed(0)}%)
                    </span>
                  )}
                </div>
              )}
              <p className="text-xs text-stone-500 mt-1">
                {r.ingredientes.map((ing) => `${ing.insumo_nome} (${ing.quantidade_necessaria} ${ing.unidade})`).join(' · ')}
              </p>
            </li>
          ))}
          {receitas.length === 0 && <p className="text-sm text-stone-500">Nenhuma receita cadastrada.</p>}
        </ul>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-3">Histórico de cardápio</h2>
        <ul className="space-y-1">
          {historico.map((h) => (
            <li key={h.id} className="bg-white rounded-lg shadow-sm px-3 py-2 text-sm flex justify-between">
              <span>{h.receita_nome}</span>
              <span className="text-stone-500">{new Date(h.data).toLocaleDateString('pt-BR')}</span>
            </li>
          ))}
          {historico.length === 0 && <p className="text-sm text-stone-500">Nenhum prato servido ainda.</p>}
        </ul>
      </div>

      {mostrarForm && (
        <FormReceita
          insumos={insumos}
          onFechar={() => setMostrarForm(false)}
          onSalvo={() => { setMostrarForm(false); carregar(); }}
        />
      )}
      {receitaEditando && (
        <FormReceita
          receita={receitaEditando}
          insumos={insumos}
          onFechar={() => setReceitaEditando(null)}
          onSalvo={() => { setReceitaEditando(null); carregar(); }}
        />
      )}
    </div>
  );
}

function FormReceita({ receita, insumos, onFechar, onSalvo }) {
  const editando = Boolean(receita);
  const [nome, setNome] = useState(receita ? receita.nome : '');
  const [precoVenda, setPrecoVenda] = useState(receita && receita.preco_venda ? receita.preco_venda : '');
  const [linhas, setLinhas] = useState(
    receita && receita.ingredientes.length
      ? receita.ingredientes.map((ing) => ({
          insumo_id: String(ing.insumo_id),
          quantidade_necessaria: ing.quantidade_necessaria,
          unidade: ing.unidade,
        }))
      : [{ insumo_id: '', quantidade_necessaria: '', unidade: '' }]
  );

  const atualizar = (idx, campo, valor) => {
    const copia = [...linhas];
    copia[idx] = { ...copia[idx], [campo]: valor };
    setLinhas(copia);
  };
  // Ao escolher o insumo, já adota a unidade dele como padrão da linha.
  const escolherInsumo = (idx, insumoId) => {
    const insumo = insumos.find((i) => i.id === Number(insumoId));
    const copia = [...linhas];
    copia[idx] = { ...copia[idx], insumo_id: insumoId, unidade: insumo ? insumo.unidade : '' };
    setLinhas(copia);
  };
  const adicionarLinha = () => setLinhas([...linhas, { insumo_id: '', quantidade_necessaria: '', unidade: '' }]);
  const removerLinha = (idx) => setLinhas(linhas.filter((_, i) => i !== idx));

  async function salvar(e) {
    e.preventDefault();
    const ingredientes = linhas
      .filter((l) => l.insumo_id && l.quantidade_necessaria)
      .map((l) => ({ insumo_id: Number(l.insumo_id), quantidade_necessaria: Number(l.quantidade_necessaria), unidade: l.unidade }));
    if (ingredientes.length === 0) { alert('Adicione ao menos um ingrediente.'); return; }
    const corpo = { nome, ingredientes, preco_venda: Number(precoVenda) || 0 };
    try {
      if (editando) {
        await api(`/receitas/${receita.id}`, { method: 'PUT', body: JSON.stringify(corpo) });
      } else {
        await api('/receitas', { method: 'POST', body: JSON.stringify(corpo) });
      }
    } catch (err) {
      alert(err.message);
      return;
    }
    onSalvo();
  }

  return (
    <Modal titulo={editando ? 'Editar receita' : 'Nova receita'} onFechar={onFechar}>
      <form onSubmit={salvar} className="space-y-3">
        <Campo label="Nome do prato">
          <input required value={nome} onChange={(e) => setNome(e.target.value)} className="input" placeholder="Ex.: Frango grelhado" />
        </Campo>
        <Campo label="Preço de venda (R$) — opcional">
          <input type="number" step="0.01" min="0" value={precoVenda} onChange={(e) => setPrecoVenda(e.target.value)} className="input" placeholder="0,00" />
        </Campo>

        <p className="text-sm font-medium text-stone-600">
          Ingredientes <span className="font-normal text-stone-400">(quantidade na unidade do insumo)</span>
        </p>
        {linhas.map((linha, idx) => {
          // Insumo escolhido nesta linha -> define quais unidades a Qtd aceita.
          const insumoSel = insumos.find((i) => i.id === Number(linha.insumo_id));
          const opcoesUnidade = insumoSel ? unidadesCompativeis(insumoSel.unidade) : [];
          return (
            <div key={idx} className="flex gap-2 items-center">
              <select
                value={linha.insumo_id}
                onChange={(e) => escolherInsumo(idx, e.target.value)}
                className="input flex-1">
                <option value="">Selecione…</option>
                {insumos.map((i) => <option key={i.id} value={i.id}>{i.nome} ({i.unidade})</option>)}
              </select>
              <input
                type="number" step="0.001" min="0" placeholder="Qtd"
                value={linha.quantidade_necessaria}
                onChange={(e) => atualizar(idx, 'quantidade_necessaria', e.target.value)}
                className="input w-20" />
              <select
                value={linha.unidade}
                onChange={(e) => atualizar(idx, 'unidade', e.target.value)}
                disabled={!insumoSel}
                className="input w-20 disabled:bg-stone-100 disabled:text-stone-400">
                {opcoesUnidade.length === 0 && <option value="">un</option>}
                {opcoesUnidade.map((u) => <option key={u} value={u}>{u}</option>)}
              </select>
              {linhas.length > 1 && (
                <button type="button" onClick={() => removerLinha(idx)} className="text-stone-400 text-lg">×</button>
              )}
            </div>
          );
        })}
        <button type="button" onClick={adicionarLinha} className="text-sm text-orange-600 font-medium">
          + adicionar ingrediente
        </button>

        <button className="w-full bg-orange-600 text-white font-semibold py-2 rounded-lg">
          {editando ? 'Salvar alterações' : 'Salvar receita'}
        </button>
      </form>
    </Modal>
  );
}

// ---------------------------------------------------------------------------
// Banner de alertas (F5) — aparece em todas as telas
// ---------------------------------------------------------------------------
function BannerAlertas() {
  const [alertas, setAlertas] = useState([]);
  useEffect(() => { api('/alertas').then(setAlertas).catch(() => {}); }, []);
  if (alertas.length === 0) return null;
  return (
    <div className="bg-red-50 border border-red-200 rounded-xl px-3 py-2">
      <p className="text-xs font-semibold text-red-700">
        ⚠️ {alertas.length} insumo(s) vencendo em até 3 dias:
      </p>
      <p className="text-xs text-red-600">
        {alertas.map((a) => `${a.nome} (${textoDias(a.dias_validade)})`).join(' · ')}
      </p>
    </div>
  );
}

// Banner de estoque baixo — insumos abaixo do mínimo configurado.
function BannerEstoqueBaixo() {
  const [baixos, setBaixos] = useState([]);
  useEffect(() => {
    api('/insumos').then((todos) => setBaixos(todos.filter((i) => i.abaixo_minimo))).catch(() => {});
  }, []);
  if (baixos.length === 0) return null;
  return (
    <div className="bg-amber-50 border border-amber-200 rounded-xl px-3 py-2">
      <p className="text-xs font-semibold text-amber-700">
        📉 {baixos.length} insumo(s) abaixo do estoque mínimo:
      </p>
      <p className="text-xs text-amber-600">
        {baixos.map((b) => `${b.nome} (${b.quantidade}/${b.estoque_minimo} ${b.unidade})`).join(' · ')}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Reutilizáveis: Modal e Campo
// ---------------------------------------------------------------------------
function Modal({ titulo, onFechar, children }) {
  return (
    <div className="fixed inset-0 bg-black/40 flex items-end sm:items-center justify-center z-20" onClick={onFechar}>
      <div className="bg-white w-full sm:max-w-md rounded-t-2xl sm:rounded-2xl p-4 max-h-[90vh] overflow-y-auto"
           onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-bold text-lg">{titulo}</h3>
          <button onClick={onFechar} className="text-stone-400 text-2xl leading-none">×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

function Campo({ label, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      <span className="text-sm font-medium text-stone-600">{label}</span>
      <div className="mt-1">{children}</div>
    </label>
  );
}

// ---------------------------------------------------------------------------
// Tela 4 — Dashboard
// ---------------------------------------------------------------------------
function TelaDashboard() {
  const [dados, setDados] = useState(null);
  const [perdas, setPerdas] = useState([]);

  useEffect(() => {
    api('/dashboard').then(setDados).catch(() => {});
    api('/desperdicio').then(setPerdas).catch(() => {});
  }, []);

  if (!dados) return <div className="p-4 text-sm text-stone-500">Carregando…</div>;

  const { estoque, pratos_mais_servidos, valor_estoque, desperdicio_total, estoque_baixo } = dados;
  const maximo = Math.max(...pratos_mais_servidos.map((p) => p.vezes), 1);

  return (
    <div className="p-4 space-y-6">
      <h2 className="text-xl font-bold">Resumo</h2>

      {/* Cards de estoque */}
      <div>
        <p className="text-sm font-semibold text-stone-500 mb-2">Situação do estoque</p>
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-white rounded-xl shadow-sm p-3 text-center">
            <p className="text-2xl font-bold">{estoque.total}</p>
            <p className="text-xs text-stone-500">Total</p>
          </div>
          <div className="bg-green-50 rounded-xl shadow-sm p-3 text-center">
            <p className="text-2xl font-bold text-green-700">{estoque.ok}</p>
            <p className="text-xs text-green-600">OK</p>
          </div>
          <div className="bg-yellow-50 rounded-xl shadow-sm p-3 text-center">
            <p className="text-2xl font-bold text-yellow-700">{estoque.atencao}</p>
            <p className="text-xs text-yellow-600">Atenção</p>
          </div>
          <div className="bg-red-50 rounded-xl shadow-sm p-3 text-center">
            <p className="text-2xl font-bold text-red-700">{estoque.critico}</p>
            <p className="text-xs text-red-600">Crítico</p>
          </div>
        </div>
        {estoque_baixo > 0 && (
          <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mt-2">
            📉 {estoque_baixo} insumo(s) abaixo do estoque mínimo — veja em Compras.
          </p>
        )}
      </div>

      {/* Valor em estoque + desperdício */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-white rounded-xl shadow-sm p-4">
          <p className="text-xs font-semibold text-stone-500">Valor em estoque</p>
          <p className="text-xl font-bold text-orange-600 mt-1">R$ {valor_estoque.toFixed(2)}</p>
        </div>
        <div className="bg-white rounded-xl shadow-sm p-4">
          <p className="text-xs font-semibold text-stone-500">Perda acumulada</p>
          <p className="text-xl font-bold text-red-600 mt-1">R$ {(desperdicio_total || 0).toFixed(2)}</p>
        </div>
      </div>

      {/* Desperdício recente */}
      {perdas.length > 0 && (
        <div>
          <p className="text-sm font-semibold text-stone-500 mb-2">Perdas recentes</p>
          <ul className="space-y-1">
            {perdas.slice(0, 5).map((p) => (
              <li key={p.id} className="bg-white rounded-lg shadow-sm px-3 py-2 text-sm flex justify-between">
                <span className="truncate">{p.insumo_nome} <span className="text-stone-400">· {p.motivo}</span></span>
                <span className="text-red-600 shrink-0 ml-2">−R$ {p.valor_perdido.toFixed(2)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Top pratos */}
      <div>
        <p className="text-sm font-semibold text-stone-500 mb-2">Pratos mais servidos</p>
        {pratos_mais_servidos.length === 0
          ? <p className="text-sm text-stone-400">Nenhum prato servido ainda.</p>
          : (
            <ul className="space-y-2">
              {pratos_mais_servidos.map((p) => (
                <li key={p.nome} className="bg-white rounded-xl shadow-sm p-3">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="font-semibold truncate">{p.nome}</span>
                    <span className="text-stone-500 shrink-0 ml-2">{p.vezes}x</span>
                  </div>
                  <div className="w-full bg-stone-100 rounded-full h-2">
                    <div
                      className="bg-orange-500 h-2 rounded-full"
                      style={{ width: `${(p.vezes / maximo) * 100}%` }}
                    />
                  </div>
                </li>
              ))}
            </ul>
          )
        }
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tela 5 — Lista de compras
// ---------------------------------------------------------------------------
function TelaCompras() {
  const [dados, setDados] = useState(null);

  useEffect(() => { api('/compras').then(setDados).catch(() => {}); }, []);

  if (!dados) return <div className="p-4 text-sm text-stone-500">Carregando…</div>;

  return (
    <div className="p-4 space-y-4">
      <h2 className="text-xl font-bold">Lista de compras</h2>
      <p className="text-sm text-stone-500">
        O que falta para fazer todas as receitas pelo menos uma vez.
      </p>

      {dados.itens.length === 0 ? (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 text-sm text-green-700">
          ✅ Estoque cobre todas as receitas. Nada a comprar.
        </div>
      ) : (
        <>
          <ul className="space-y-2">
            {dados.itens.map((i) => (
              <li key={i.insumo_id} className="bg-white rounded-xl shadow-sm p-3 flex items-center gap-3">
                <div className="flex-1 min-w-0">
                  <p className="font-semibold truncate">{i.nome}</p>
                  <p className="text-xs text-stone-500">
                    Tem {i.em_estoque} {i.unidade} · alvo {i.necessario} {i.unidade}
                  </p>
                  {i.motivo && (
                    <span className="inline-block mt-0.5 text-xs text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full">
                      {i.motivo}
                    </span>
                  )}
                </div>
                <div className="text-right shrink-0">
                  <p className="text-sm font-bold text-orange-600">
                    comprar {i.comprar} {i.unidade}
                  </p>
                  {i.custo_estimado > 0 && (
                    <p className="text-xs text-stone-500">≈ R$ {i.custo_estimado.toFixed(2)}</p>
                  )}
                </div>
              </li>
            ))}
          </ul>
          {dados.total_estimado > 0 && (
            <div className="bg-white rounded-xl shadow-sm p-4 flex justify-between items-center">
              <span className="text-sm font-semibold text-stone-500">Custo estimado total</span>
              <span className="text-xl font-bold text-orange-600">R$ {dados.total_estimado.toFixed(2)}</span>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// App + navegação por abas
// ---------------------------------------------------------------------------
const ABAS = [
  { id: 'estoque',   rotulo: 'Estoque',  icone: '📦', Tela: TelaEstoque },
  { id: 'sugestao',  rotulo: 'Hoje',     icone: '🍽️', Tela: TelaSugestao },
  { id: 'receitas',  rotulo: 'Receitas', icone: '📖', Tela: TelaReceitas },
  { id: 'compras',   rotulo: 'Compras',  icone: '🛒', Tela: TelaCompras },
  { id: 'dashboard', rotulo: 'Resumo',   icone: '📊', Tela: TelaDashboard },
];

function App() {
  const [aba, setAba] = useState('sugestao');
  const Tela = ABAS.find((a) => a.id === aba).Tela;

  return (
    <div className="max-w-md mx-auto min-h-screen bg-stone-100 pb-20">
      <Cabecalho />
      <main><Tela /></main>

      {/* Navegação inferior (estilo app de celular) */}
      <nav className="fixed bottom-0 inset-x-0 max-w-md mx-auto bg-white border-t border-stone-200 flex">
        {ABAS.map((a) => (
          <button
            key={a.id}
            onClick={() => setAba(a.id)}
            className={`flex-1 py-2 text-center text-xs ${aba === a.id ? 'text-orange-600 font-bold' : 'text-stone-500'}`}>
            <div className="text-xl leading-none">{a.icone}</div>
            {a.rotulo}
          </button>
        ))}
      </nav>
    </div>
  );
}

// Estilo base dos inputs (aplicado via classe utilitária do Tailwind play CDN).
const estilo = document.createElement('style');
estilo.textContent = `.input{width:100%;border:1px solid #d6d3d1;border-radius:0.5rem;padding:0.5rem 0.75rem;font-size:0.95rem;background:#fff}`;
document.head.appendChild(estilo);

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
document.body.style.visibility = 'visible';
