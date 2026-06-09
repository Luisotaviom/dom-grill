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
      <h1 className="text-lg font-bold leading-tight">🔥 Dom Grill</h1>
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
              <p className="font-semibold truncate">{i.nome}</p>
              <p className="text-xs text-stone-500">
                {i.categoria} · {i.quantidade} {i.unidade}
              </p>
            </div>
            <div className="text-right">
              <p className={`text-xs font-medium ${SEMAFORO[i.status].texto}`}>{textoDias(i.dias_validade)}</p>
              <button onClick={() => remover(i.id)} className="text-xs text-stone-400 hover:text-red-500">
                remover
              </button>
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
    </div>
  );
}

function FormInsumo({ onFechar, onSalvo }) {
  const [form, setForm] = useState({
    nome: '', categoria: 'Proteína', quantidade: '', unidade: 'kg', validade: '',
  });
  const set = (campo) => (e) => setForm({ ...form, [campo]: e.target.value });

  async function salvar(e) {
    e.preventDefault();
    await api('/insumos', { method: 'POST', body: JSON.stringify(form) });
    onSalvo();
  }

  return (
    <Modal titulo="Novo insumo" onFechar={onFechar}>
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
        <button className="w-full bg-orange-600 text-white font-semibold py-2 rounded-lg">Salvar</button>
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
    await api('/historico', { method: 'POST', body: JSON.stringify({ receita_id: receitaId }) });
    buscar(); // o prato sai da lista (entra na janela de não repetição)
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
          {dados.sugestoes.map((s, idx) => (
            <div key={s.receita_id} className="bg-white rounded-xl shadow-sm p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-bold">
                    {idx === 0 && <span className="text-orange-600">⭐ </span>}
                    {s.nome}
                  </p>
                  <p className="text-xs text-stone-500">
                    Ingrediente mais perto de vencer: {textoDias(s.vencimento_mais_proximo)}
                  </p>
                </div>
                <button
                  onClick={() => marcarServido(s.receita_id)}
                  className="shrink-0 bg-green-600 text-white text-xs font-semibold px-3 py-2 rounded-lg active:scale-95">
                  Marcar servido
                </button>
              </div>
              <ul className="mt-2 flex flex-wrap gap-1">
                {s.ingredientes.map((ing) => (
                  <li key={ing.nome} className="text-xs bg-stone-100 rounded px-2 py-0.5">
                    {ing.nome} ({ing.necessario} {ing.unidade})
                  </li>
                ))}
              </ul>
            </div>
          ))}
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
                <button onClick={() => remover(r.id)} className="text-xs text-stone-400 hover:text-red-500">remover</button>
              </div>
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
    </div>
  );
}

function FormReceita({ insumos, onFechar, onSalvo }) {
  const [nome, setNome] = useState('');
  const [linhas, setLinhas] = useState([{ insumo_id: '', quantidade_necessaria: '', unidade: '' }]);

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
    await api('/receitas', { method: 'POST', body: JSON.stringify({ nome, ingredientes }) });
    onSalvo();
  }

  return (
    <Modal titulo="Nova receita" onFechar={onFechar}>
      <form onSubmit={salvar} className="space-y-3">
        <Campo label="Nome do prato">
          <input required value={nome} onChange={(e) => setNome(e.target.value)} className="input" placeholder="Ex.: Frango grelhado" />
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

        <button className="w-full bg-orange-600 text-white font-semibold py-2 rounded-lg">Salvar receita</button>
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
    <div className="bg-red-50 border-b border-red-200 px-4 py-2">
      <p className="text-xs font-semibold text-red-700">
        ⚠️ {alertas.length} insumo(s) vencendo em até 3 dias:
      </p>
      <p className="text-xs text-red-600">
        {alertas.map((a) => `${a.nome} (${textoDias(a.dias_validade)})`).join(' · ')}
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
// App + navegação por abas
// ---------------------------------------------------------------------------
const ABAS = [
  { id: 'estoque',  rotulo: 'Estoque',  icone: '📦', Tela: TelaEstoque },
  { id: 'sugestao', rotulo: 'Hoje',     icone: '🍽️', Tela: TelaSugestao },
  { id: 'receitas', rotulo: 'Receitas', icone: '📖', Tela: TelaReceitas },
];

function App() {
  const [aba, setAba] = useState('sugestao');
  const Tela = ABAS.find((a) => a.id === aba).Tela;

  return (
    <div className="max-w-md mx-auto min-h-screen bg-stone-100 pb-20">
      <Cabecalho />
      <BannerAlertas />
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
