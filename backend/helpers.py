"""
Funções utilitárias compartilhadas pelas rotas.
"""

from datetime import date


def hoje_iso():
    """Data de hoje no formato ISO (YYYY-MM-DD), sem componente de hora."""
    return date.today().isoformat()


def dias_ate_validade(validade_iso):
    """Quantos dias faltam (pode ser negativo) entre hoje e uma data ISO."""
    hoje = date.fromisoformat(hoje_iso())
    validade = date.fromisoformat(validade_iso)
    return (validade - hoje).days


def status_validade(validade_iso):
    """
    Semáforo de validade (regra F1):
        verde    -> mais de 5 dias
        amarelo  -> 3 a 5 dias
        vermelho -> menos de 3 dias (inclui vencidos)
    """
    dias = dias_ate_validade(validade_iso)
    if dias < 3:
        return "vermelho"
    if dias <= 5:
        return "amarelo"
    return "verde"


# Unidades suportadas, agrupadas por grandeza.
# `em_base` = quanto vale 1 dessa unidade na unidade-base da grandeza
# (massa em g, volume em mL, contagem em un). Isso permite converter
# entre unidades da MESMA grandeza (ex.: kg <-> g <-> mg).
UNIDADES = {
    "mg": {"dimensao": "massa", "em_base": 0.001},
    "g": {"dimensao": "massa", "em_base": 1},
    "kg": {"dimensao": "massa", "em_base": 1000},
    "mL": {"dimensao": "volume", "em_base": 1},
    "L": {"dimensao": "volume", "em_base": 1000},
    "un": {"dimensao": "contagem", "em_base": 1},
}


def dimensao_de(unidade):
    u = UNIDADES.get(unidade)
    return u["dimensao"] if u else None


def converter(qtd, de, para):
    """Converte `qtd` da unidade `de` para a unidade `para` (mesma grandeza)."""
    ud = UNIDADES.get(de)
    up = UNIDADES.get(para)
    if not ud or not up:
        raise ValueError(f"Unidade desconhecida: {de if not ud else para}")
    if ud["dimensao"] != up["dimensao"]:
        raise ValueError(
            f"Não é possível converter {de} em {para} (grandezas diferentes)."
        )
    return (qtd * ud["em_base"]) / up["em_base"]
