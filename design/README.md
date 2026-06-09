# Design — Dom Grill (mockup das telas)

`dom-grill.svg` é o mockup das 3 telas do app (Estoque, Sugestão do dia,
Receitas & histórico), no mesmo estilo visual do app real (paleta laranja/stone
e o semáforo verde/amarelo/vermelho).

## Como abrir no Figma

Arraste o arquivo `dom-grill.svg` do Finder direto para o canvas do Figma.
Ele entra como **camadas editáveis**: retângulos viram frames/rects, os textos
viram texto editável e o semáforo vira círculos. Não precisa de plugin.

## Como regenerar

```bash
python design/build_svg.py
```

Edite as telas em `build_svg.py` (cores em `COR`, conteúdo em cada `tela_xxx()`)
e rode de novo para atualizar o `.svg`.
