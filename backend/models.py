"""
Modelos de domínio — Dom Grill.

Demonstra os 4 pilares da OO:
  - Abstração   : Insumo é abstrato (não pode ser instanciado diretamente).
  - Encapsulamento: atributos privados expostos via @property.
  - Herança     : Proteina, EstoqueSeco e Perecivel herdam de Insumo.
  - Polimorfismo: cada subclasse implementa `categoria` de forma diferente.
"""

from abc import ABC, abstractmethod

from helpers import converter, dias_ate_validade, status_validade


# ---------------------------------------------------------------------------
# Modelos de Insumo
# ---------------------------------------------------------------------------

class Insumo(ABC):
    """
    Modelo abstrato base para itens do estoque.
    Não pode ser instanciado diretamente — use Proteina, EstoqueSeco ou Perecivel.
    """

    CATEGORIAS_VALIDAS = ("Proteína", "Estoque Seco", "Perecível")

    def __init__(self, id, nome, quantidade, unidade, validade, preco_unitario=0, estoque_minimo=0):
        self._id = id
        self._nome = nome
        self._quantidade = float(quantidade)
        self._unidade = unidade
        self._validade = validade
        self._preco_unitario = float(preco_unitario or 0)
        self._estoque_minimo = float(estoque_minimo or 0)

    # --- Encapsulamento: atributos privados acessados via properties ---

    @property
    def id(self):
        return self._id

    @property
    def nome(self):
        return self._nome

    @property
    def quantidade(self):
        return self._quantidade

    @quantidade.setter
    def quantidade(self, valor):
        if valor < 0:
            raise ValueError("Quantidade não pode ser negativa.")
        self._quantidade = float(valor)

    @property
    def unidade(self):
        return self._unidade

    @property
    def validade(self):
        return self._validade

    @property
    def preco_unitario(self):
        return self._preco_unitario

    @property
    def estoque_minimo(self):
        return self._estoque_minimo

    @property
    def abaixo_minimo(self) -> bool:
        """True quando há um mínimo definido e o estoque está abaixo dele."""
        return self._estoque_minimo > 0 and self._quantidade < self._estoque_minimo

    # --- Abstração + Polimorfismo: subclasses obrigadas a implementar ---

    @property
    @abstractmethod
    def categoria(self) -> str:
        """Retorna a categoria do insumo. Cada subclasse define a sua."""

    # --- Métodos concretos compartilhados por todas as subclasses ---

    @property
    def dias_validade(self):
        return dias_ate_validade(self._validade)

    @property
    def status(self):
        return status_validade(self._validade)

    def esta_disponivel(self) -> bool:
        return self._quantidade > 0

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nome": self._nome,
            "categoria": self.categoria,
            "quantidade": self._quantidade,
            "unidade": self._unidade,
            "validade": self._validade,
            "dias_validade": self.dias_validade,
            "status": self.status,
            "preco_unitario": self._preco_unitario,
            "estoque_minimo": self._estoque_minimo,
            "abaixo_minimo": self.abaixo_minimo,
        }

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self._id}, nome={self._nome!r})"


class Proteina(Insumo):
    """Insumo do tipo Proteína — carnes, peixes e ovos. (Herança de Insumo)"""

    @property
    def categoria(self) -> str:
        return "Proteína"


class EstoqueSeco(Insumo):
    """Insumo não-perecível — arroz, feijão, massas. (Herança de Insumo)"""

    @property
    def categoria(self) -> str:
        return "Estoque Seco"


class Perecivel(Insumo):
    """Insumo perecível — legumes, laticínios e folhas. (Herança de Insumo)"""

    @property
    def categoria(self) -> str:
        return "Perecível"


_MAPA_CATEGORIA = {
    "Proteína": Proteina,
    "Estoque Seco": EstoqueSeco,
    "Perecível": Perecivel,
}


def criar_insumo(row: dict) -> Insumo:
    """
    Instancia o subtipo concreto de Insumo a partir de um dict do banco.
    Polimorfismo: o chamador não precisa saber qual subclasse usar.
    """
    cls = _MAPA_CATEGORIA.get(row["categoria"])
    if cls is None:
        raise ValueError(f"Categoria desconhecida: {row['categoria']}")
    return cls(
        id=row["id"],
        nome=row["nome"],
        quantidade=row["quantidade"],
        unidade=row["unidade"],
        validade=row["validade"],
        preco_unitario=row.get("preco_unitario", 0),
        estoque_minimo=row.get("estoque_minimo", 0),
    )


# ---------------------------------------------------------------------------
# Modelos de Receita
# ---------------------------------------------------------------------------

class Ingrediente:
    """Vínculo entre uma Receita e um Insumo, com a quantidade necessária."""

    def __init__(self, id, insumo_id, insumo_nome, quantidade_necessaria, unidade, unidade_estoque, preco_insumo=0):
        self._id = id
        self._insumo_id = insumo_id
        self._insumo_nome = insumo_nome
        self._quantidade_necessaria = float(quantidade_necessaria)
        self._unidade = unidade
        self._unidade_estoque = unidade_estoque
        self._preco_insumo = float(preco_insumo or 0)

    @property
    def id(self): return self._id
    @property
    def insumo_id(self): return self._insumo_id
    @property
    def insumo_nome(self): return self._insumo_nome
    @property
    def quantidade_necessaria(self): return self._quantidade_necessaria
    @property
    def unidade(self): return self._unidade
    @property
    def unidade_estoque(self): return self._unidade_estoque
    @property
    def preco_insumo(self): return self._preco_insumo

    @property
    def custo(self) -> float:
        """Custo deste ingrediente na receita (converte para unidade do estoque)."""
        if self._preco_insumo <= 0:
            return 0.0
        qtd_estoque = converter(self._quantidade_necessaria, self._unidade, self._unidade_estoque)
        return round(qtd_estoque * self._preco_insumo, 4)

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "insumo_id": self._insumo_id,
            "insumo_nome": self._insumo_nome,
            "quantidade_necessaria": self._quantidade_necessaria,
            "unidade": self._unidade,
            "unidade_estoque": self._unidade_estoque,
        }


class Receita:
    """Prato do cardápio com nome e lista de ingredientes."""

    def __init__(self, id, nome, ingredientes=None, preco_venda=0):
        self._id = id
        self._nome = nome
        self._ingredientes = list(ingredientes) if ingredientes else []
        self._preco_venda = float(preco_venda or 0)

    @property
    def id(self): return self._id
    @property
    def nome(self): return self._nome
    @property
    def ingredientes(self): return self._ingredientes
    @property
    def preco_venda(self): return self._preco_venda

    @property
    def custo_total(self) -> float:
        return round(sum(i.custo for i in self._ingredientes), 2)

    @property
    def margem(self) -> float:
        """Lucro em R$ (venda - custo). Só faz sentido se houver preço de venda."""
        if self._preco_venda <= 0:
            return 0.0
        return round(self._preco_venda - self.custo_total, 2)

    @property
    def margem_pct(self) -> float:
        """Margem como % do preço de venda."""
        if self._preco_venda <= 0:
            return 0.0
        return round((self.margem / self._preco_venda) * 100, 1)

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nome": self._nome,
            "ingredientes": [i.to_dict() for i in self._ingredientes],
            "custo_total": self.custo_total,
            "preco_venda": self._preco_venda,
            "margem": self.margem,
            "margem_pct": self.margem_pct,
        }


# ---------------------------------------------------------------------------
# Modelo de Histórico
# ---------------------------------------------------------------------------

class HistoricoCardapio:
    """Registro de que uma Receita foi servida em uma data específica."""

    def __init__(self, id, receita_id, receita_nome, data):
        self._id = id
        self._receita_id = receita_id
        self._receita_nome = receita_nome
        self._data = data

    @property
    def id(self): return self._id
    @property
    def receita_id(self): return self._receita_id
    @property
    def receita_nome(self): return self._receita_nome
    @property
    def data(self): return self._data

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "receita_id": self._receita_id,
            "receita_nome": self._receita_nome,
            "data": self._data,
        }


# ---------------------------------------------------------------------------
# Modelo de Desperdício
# ---------------------------------------------------------------------------

class Desperdicio:
    """Registro de um insumo perdido (vencido, estragado, etc.) e o valor em R$."""

    def __init__(self, id, insumo_id, insumo_nome, quantidade, unidade, motivo, valor_perdido, data):
        self._id = id
        self._insumo_id = insumo_id
        self._insumo_nome = insumo_nome
        self._quantidade = float(quantidade)
        self._unidade = unidade
        self._motivo = motivo
        self._valor_perdido = float(valor_perdido or 0)
        self._data = data

    @property
    def id(self): return self._id
    @property
    def insumo_id(self): return self._insumo_id
    @property
    def insumo_nome(self): return self._insumo_nome
    @property
    def quantidade(self): return self._quantidade
    @property
    def unidade(self): return self._unidade
    @property
    def motivo(self): return self._motivo
    @property
    def valor_perdido(self): return self._valor_perdido
    @property
    def data(self): return self._data

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "insumo_id": self._insumo_id,
            "insumo_nome": self._insumo_nome,
            "quantidade": self._quantidade,
            "unidade": self._unidade,
            "motivo": self._motivo,
            "valor_perdido": round(self._valor_perdido, 2),
            "data": self._data,
        }
