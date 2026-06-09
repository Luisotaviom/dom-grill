"""
Gera design/dom-grill.svg — as 3 telas do app (Estoque, Sugestão do dia,
Receitas & histórico) num único SVG importável direto no Figma (arraste
o arquivo para o canvas; vira camadas editáveis). Não depende de plugin.

Rode com: python design/build_svg.py
"""

from pathlib import Path

# --- Paleta (espelha o Tailwind usado no app) ------------------------------
COR = {
    "laranja": "#ea580c", "stone100": "#f5f5f4", "stone200": "#e7e5e4", "stone400": "#a8a29e",
    "stone500": "#78716c", "stone800": "#292524", "branco": "#ffffff", "verde": "#22c55e",
    "verde600": "#16a34a", "amarelo": "#facc15", "vermelho": "#ef4444", "vermelho50": "#fef2f2",
    "vermelho700": "#b91c1c", "laranja200": "#fed7aa",
}


def escapar(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# O SVG é montado relativo à tela atual; `ox`/`oy` deslocam para a posição do board.
_out = []
_ox = 0
_oy = 0


def rect(x, y, w, h, cor, rx=0):
    rx_attr = f' rx="{rx}"' if rx else ""
    _out.append(
        f'<rect x="{_ox + x}" y="{_oy + y}" width="{w}" height="{h}"{rx_attr} fill="{cor}"/>'
    )


def circle(x, y, size, cor):
    _out.append(
        f'<circle cx="{_ox + x + size / 2}" cy="{_oy + y + size / 2}" r="{size / 2}" fill="{cor}"/>'
    )


def text(x, y, w, s, size=14, bold=False, cor=None, align="start"):
    if cor is None:
        cor = COR["stone800"]
    anchor = "middle" if align == "center" else "end" if align == "right" else "start"
    tx = x + w / 2 if align == "center" else x + w if align == "right" else x
    weight = 700 if bold else 400
    _out.append(
        f'<text x="{_ox + tx}" y="{_oy + y + size}" font-size="{size}" font-weight="{weight}" '
        f'fill="{cor}" text-anchor="{anchor}">{escapar(s)}</text>'
    )


# --- Dimensões -------------------------------------------------------------
W, H, PAD = 390, 844, 16
CARD_W = W - PAD * 2
GAP = 50


# --- Blocos reutilizáveis --------------------------------------------------
def moldura(cor=None):
    rect(0, 0, W, H, cor or COR["stone100"], 24)


def header():
    rect(0, 0, W, 64, COR["laranja"])
    text(PAD, 12, 200, "🔥 Dom Grill", size=18, bold=True, cor=COR["branco"])
    text(PAD, 38, 320, "Estoque & cardápio do dia · Taquari/RS", size=11, cor=COR["laranja200"])


def banner():
    rect(0, 64, W, 50, COR["vermelho50"])
    text(PAD, 72, CARD_W, "⚠️ 4 insumo(s) vencendo em até 3 dias:", size=12, bold=True, cor=COR["vermelho700"])
    text(PAD, 90, CARD_W, "Filé de tilápia (vence amanhã) · Peito de frango (2 d) · Alface (2 d) · Tomate (3 d)", size=11, cor=COR["vermelho"])


def nav(ativo):
    rect(0, H - 64, W, 64, COR["branco"])
    rect(0, H - 64, W, 1, COR["stone200"])
    for i, (icone, rotulo) in enumerate([("📦", "Estoque"), ("🍽️", "Hoje"), ("📖", "Receitas")]):
        cor = COR["laranja"] if i == ativo else COR["stone500"]
        cx = i * (W / 3)
        text(cx, H - 54, W / 3, icone, size=20, align="center")
        text(cx, H - 26, W / 3, rotulo, size=11, bold=(i == ativo), cor=cor, align="center")


def card(y, h):
    rect(PAD, y, CARD_W, h, COR["branco"], 12)


# --- Tela 1: Estoque -------------------------------------------------------
def tela_estoque():
    moldura()
    header()
    banner()
    y = 130
    text(PAD, y, 200, "Estoque", size=20, bold=True)
    rect(W - PAD - 130, y - 6, 130, 36, COR["laranja"], 8)
    text(W - PAD - 130, y + 2, 130, "+ Novo insumo", size=13, bold=True, cor=COR["branco"], align="center")
    y += 44

    cx = PAD
    for i, ch in enumerate(["Todos", "Proteína", "Estoque Seco", "Perecível"]):
        lw = 28 + len(ch) * 7
        on = i == 0
        rect(cx, y, lw, 28, COR["stone800"] if on else COR["branco"], 14)
        text(cx, y + 6, lw, ch, size=12, cor=COR["branco"] if on else COR["stone800"], align="center")
        cx += lw + 8
    y += 44

    linhas = [
        ("Filé de tilápia", "Proteína · 3 kg", "vence amanhã", COR["vermelho"]),
        ("Peito de frango", "Proteína · 8 kg", "vence em 2 d", COR["vermelho"]),
        ("Carne moída", "Proteína · 5 kg", "vence em 4 d", COR["amarelo"]),
        ("Arroz branco", "Estoque Seco · 20 kg", "vence em 120 d", COR["verde"]),
        ("Batata", "Perecível · 10 kg", "vence em 6 d", COR["verde"]),
    ]
    for nome, sub, prazo, cor in linhas:
        card(y, 56)
        circle(PAD + 14, y + 22, 12, cor)
        text(PAD + 36, y + 12, 200, nome, size=14, bold=True)
        text(PAD + 36, y + 32, 220, sub, size=11, cor=COR["stone500"])
        text(PAD + CARD_W - 124, y + 12, 108, prazo, size=11, bold=True, cor=cor, align="right")
        text(PAD + CARD_W - 124, y + 32, 108, "remover", size=11, cor=COR["stone400"], align="right")
        y += 64
    nav(0)


# --- Tela 2: Sugestão do dia ----------------------------------------------
def tela_hoje():
    moldura()
    header()
    banner()
    y = 130
    text(PAD, y, 300, "Sugestão do dia", size=20, bold=True)
    y += 40
    rect(PAD, y, CARD_W, 64, COR["laranja"], 18)
    text(PAD, y + 20, CARD_W, "🍽️  O que servir hoje?", size=18, bold=True, cor=COR["branco"], align="center")
    y += 80
    text(PAD, y, CARD_W, "Não repetir pratos dos últimos  5  dias", size=12, cor=COR["stone500"])
    y += 32
    text(PAD, y, CARD_W, "5 prato(s) possível(is), do mais urgente ao menos:", size=12, cor=COR["stone500"])
    y += 28

    cards = [
        ("⭐ Tilápia grelhada com arroz", "Mais perto de vencer: amanhã", ["Filé de tilápia (250 g)", "Arroz (200 g)"]),
        ("Frango grelhado com arroz e feijão", "Mais perto de vencer: 2 d", ["Frango (0.3 kg)", "Arroz (200 g)", "Feijão (150 g)"]),
        ("Macarrão à bolonhesa", "Mais perto de vencer: 3 d", ["Macarrão (150 g)", "Carne (0.2 kg)", "Tomate (100 g)"]),
    ]
    for nome, info, chips in cards:
        card(y, 92)
        text(PAD + 14, y + 12, CARD_W - 130, nome, size=14, bold=True)
        text(PAD + 14, y + 34, CARD_W - 130, info, size=11, cor=COR["stone500"])
        rect(PAD + CARD_W - 118, y + 12, 104, 30, COR["verde600"], 8)
        text(PAD + CARD_W - 118, y + 19, 104, "Marcar servido", size=11, bold=True, cor=COR["branco"], align="center")
        chx = PAD + 14
        for ch in chips:
            lw = 12 + len(ch) * 6
            rect(chx, y + 58, lw, 22, COR["stone100"], 4)
            text(chx, y + 62, lw, ch, size=10, cor=COR["stone500"], align="center")
            chx += lw + 6
        y += 100
    nav(1)


# --- Tela 3: Receitas e histórico -----------------------------------------
def tela_receitas():
    moldura()
    header()
    y = 84
    text(PAD, y, 200, "Receitas", size=20, bold=True)
    rect(W - PAD - 130, y - 6, 130, 36, COR["laranja"], 8)
    text(W - PAD - 130, y + 2, 130, "+ Nova receita", size=13, bold=True, cor=COR["branco"], align="center")
    y += 48

    receitas = [
        ("Frango grelhado com arroz e feijão", "Frango (0.3 kg) · Arroz (200 g) · Feijão (150 g)"),
        ("Macarrão à bolonhesa", "Macarrão (150 g) · Carne (0.2 kg) · Tomate (100 g)"),
        ("Tilápia grelhada com arroz", "Filé de tilápia (250 g) · Arroz branco (200 g)"),
    ]
    for nome, ings in receitas:
        card(y, 60)
        text(PAD + 14, y + 12, CARD_W - 90, nome, size=14, bold=True)
        text(PAD + CARD_W - 94, y + 12, 66, "remover", size=11, cor=COR["stone400"], align="right")
        text(PAD + 14, y + 34, CARD_W - 28, ings, size=11, cor=COR["stone500"])
        y += 68

    y += 12
    text(PAD, y, 300, "Histórico de cardápio", size=20, bold=True)
    y += 36
    for nome, data in [("Strogonoff de carne", "25/05/2026"), ("Marmita de linguiça", "19/05/2026")]:
        card(y, 40)
        text(PAD + 14, y + 11, 220, nome, size=13)
        text(PAD + CARD_W - 120, y + 11, 106, data, size=13, cor=COR["stone500"], align="right")
        y += 48
    nav(2)


# --- Monta o SVG completo --------------------------------------------------
def main():
    global _out, _ox, _oy

    board_w = (W + GAP) * 3 + GAP
    board_h = H + 120
    _out = [f'<rect x="0" y="0" width="{board_w}" height="{board_h}" fill="{COR["stone200"]}"/>']

    telas = [
        ("1 · Estoque", tela_estoque),
        ("2 · Sugestão do dia", tela_hoje),
        ("3 · Receitas & histórico", tela_receitas),
    ]
    for i, (rotulo, desenhar) in enumerate(telas):
        x = GAP + i * (W + GAP)
        _ox, _oy = x, 40
        text(0, 0, W, rotulo, size=16, bold=True, cor=COR["stone800"])  # rótulo acima da tela
        _oy = 80
        desenhar()

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{board_w}" height="{board_h}" '
        f'viewBox="0 0 {board_w} {board_h}" font-family="Inter, sans-serif">\n'
        + "\n".join(_out)
        + "\n</svg>\n"
    )

    saida = Path(__file__).resolve().parent / "dom-grill.svg"
    saida.write_text(svg, encoding="utf-8")
    print("Gerado:", saida, "|", len(_out), "elementos")


if __name__ == "__main__":
    main()
