#!/usr/bin/env python3
"""Gera previas/cursores.html: passe o mouse sobre cada quadro para testar o cursor."""
import base64
import io
import json

from build import DIST, RAIZ, VARIANTES
from previa import FUNDOS, imagens

TAMANHOS = (24, 32, 48)
GRUPOS = [
    ("Uso geral", {
        "default": "Seta normal", "pointer": "Links e botões", "text": "Texto",
        "vertical-text": "Texto vertical", "progress": "Trabalhando em segundo plano",
        "wait": "Aguarde", "help": "Ajuda", "context-menu": "Menu de contexto",
        "right_ptr": "Seta invertida", "center_ptr": "Seta central"}),
    ("Arrastar e soltar", {
        "openhand": "Pode arrastar", "dnd-move": "Arrastando", "copy": "Copiar",
        "alias": "Criar atalho", "no-drop": "Não pode soltar", "dnd-no-drop": "Não pode soltar (mão)",
        "not-allowed": "Proibido"}),
    ("Redimensionar e mover", {
        "size_hor": "Horizontal", "size_ver": "Vertical", "size_bdiag": "Diagonal ⤢",
        "size_fdiag": "Diagonal ⤡", "col-resize": "Coluna", "row-resize": "Linha",
        "fleur": "Mover", "all-scroll": "Rolar em todas as direções",
        "top_side": "Borda de cima", "bottom_side": "Borda de baixo",
        "left_side": "Borda esquerda", "right_side": "Borda direita",
        "top_left_corner": "Canto superior esquerdo", "top_right_corner": "Canto superior direito",
        "bottom_left_corner": "Canto inferior esquerdo",
        "bottom_right_corner": "Canto inferior direito"}),
    ("Precisão e ferramentas", {
        "crosshair": "Mira", "cell": "Célula de planilha", "color-picker": "Conta-gotas",
        "zoom-in": "Aumentar zoom", "zoom-out": "Diminuir zoom", "pencil": "Lápis",
        "draft": "Caneta"}),
    ("Outros", {
        "up-arrow": "Seta para cima", "down-arrow": "Seta para baixo",
        "left-arrow": "Seta para a esquerda", "right-arrow": "Seta para a direita",
        "pirate": "Forçar fechamento", "x-cursor": "Logotipo do X",
        "wayland-cursor": "Logotipo do Wayland"}),
]

HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cursores Agata</title>
<style>
:root { --fundo: #303744; --texto: #eceff4; }
* { box-sizing: border-box; }
body { margin: 0; min-height: 100vh; background: var(--fundo); color: var(--texto);
  font: 15px/1.5 system-ui, sans-serif; }
header { position: sticky; top: 0; z-index: 1; display: flex; flex-wrap: wrap; gap: 10px 28px;
  padding: 14px 24px; background: var(--fundo);
  border-bottom: 1px solid color-mix(in srgb, var(--texto) 20%, transparent); }
fieldset { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; border: 0; margin: 0; padding: 0; }
legend { float: left; margin-right: 6px; opacity: .75; }
button, .caixa, .quadro { border-radius: 12px;
  border: 1px solid color-mix(in srgb, var(--texto) 22%, transparent);
  background: color-mix(in srgb, var(--texto) 6%, transparent); color: inherit; font: inherit; }
button { padding: 4px 14px; }
button[aria-pressed=true] { background: var(--texto); color: var(--fundo); }
button:focus-visible { outline: 2px solid var(--texto); outline-offset: 2px; }
main { max-width: 1200px; margin: auto; padding: 8px 24px 48px; }
h2 { font-size: 17px; margin: 28px 0 10px; }
.grade { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); }
.quadro { padding: 14px 10px; text-align: center; user-select: none; }
.quadro:hover { background: color-mix(in srgb, var(--texto) 14%, transparent); }
.quadro img { display: block; width: 72px; height: 72px; margin: 0 auto 8px; }
.quadro small { display: block; opacity: .7; }
.pratica { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
.caixa { padding: 14px; }
.caixa a { color: inherit; }
</style></head><body>
<header>
<fieldset id="temas"><legend>Tema</legend></fieldset>
<fieldset id="tamanhos"><legend>Tamanho</legend></fieldset>
<fieldset id="fundos"><legend>Fundo</legend></fieldset>
</header>
<main>
<h2>Passe o mouse e experimente</h2>
<div class="pratica">
<div class="caixa" data-cursor="text">Selecione este texto com o mouse para testar o cursor de texto.</div>
<div class="caixa">Um <a href="#" data-cursor="pointer">link de exemplo</a> no meio de um texto comum.</div>
<div class="caixa" data-cursor="openhand" data-apertado="dnd-move">Clique e segure aqui: a mão fecha.</div>
</div>
<div id="grupos"></div>
</main>
<script>
const DADOS = __DADOS__;
const estado = { tema: Object.keys(DADOS.temas)[0], tamanho: 24, fundo: 0 };
let relogio;

function aplica(el, nome) {
  const quadros = DADOS.temas[estado.tema].cursores[nome][estado.tamanho];
  let i = 0;
  const mostra = () => {
    const [png, x, y] = quadros[i++ % quadros.length];
    el.style.cursor = `url(data:image/png;base64,${png}) ${x} ${y}, auto`;
  };
  clearInterval(relogio);
  mostra();
  if (quadros.length > 1) relogio = setInterval(mostra, 60);
}

function atualiza() {
  const tema = DADOS.temas[estado.tema];
  const f = tema.fundos;
  document.documentElement.style.setProperty('--fundo', f[estado.fundo]);
  document.documentElement.style.setProperty('--texto', f[1 - estado.fundo]);
  document.querySelectorAll('.quadro img').forEach(i =>
    i.src = 'data:image/png;base64,' + tema.cursores[i.dataset.nome].grande);
  document.querySelectorAll('header button').forEach(b =>
    b.setAttribute('aria-pressed', String(estado[b.dataset.chave]) === b.dataset.valor));
  document.querySelectorAll('[data-cursor]').forEach(e => aplica(e, e.dataset.cursor));
  document.querySelectorAll('header button').forEach(e => aplica(e, 'pointer'));
  aplica(document.body, 'default');
}

function botoes(id, chave, opcoes) {
  for (const [valor, rotulo] of opcoes) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = rotulo;
    b.dataset.chave = chave;
    b.dataset.valor = valor;
    b.onclick = () => { estado[chave] = valor; atualiza(); };
    document.getElementById(id).append(b);
  }
}

botoes('temas', 'tema', Object.keys(DADOS.temas).map(t => [t, t.replace('Agata-', '').replace('-', ' ')]));
botoes('tamanhos', 'tamanho', DADOS.tamanhos.map(t => [t, t]));
botoes('fundos', 'fundo', [[0, 'Escuro'], [1, 'Claro']]);

for (const [titulo, itens] of DADOS.grupos) {
  const h = document.createElement('h2');
  h.textContent = titulo;
  const grade = document.createElement('div');
  grade.className = 'grade';
  for (const [nome, uso] of Object.entries(itens)) {
    const q = document.createElement('div');
    q.className = 'quadro';
    q.dataset.cursor = nome;
    const img = document.createElement('img');
    img.alt = '';
    img.draggable = false;
    img.dataset.nome = nome;
    const s = document.createElement('small');
    s.textContent = nome;
    q.append(img, uso, s);
    grade.append(q);
  }
  document.getElementById('grupos').append(h, grade);
}

document.querySelectorAll('[data-cursor]').forEach(e => {
  e.addEventListener('mouseenter', () => aplica(e, e.dataset.cursor));
  e.addEventListener('mouseleave', () => clearInterval(relogio));
});
document.querySelectorAll('[data-apertado]').forEach(e => {
  e.addEventListener('mousedown', ev => { ev.preventDefault(); aplica(e, e.dataset.apertado); });
  for (const t of ['mouseup', 'mouseleave']) e.addEventListener(t, () => aplica(e, e.dataset.cursor));
});
document.querySelectorAll('a').forEach(a => a.addEventListener('click', e => e.preventDefault()));
atualiza();
</script></body></html>
"""


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def main():
    temas = {}
    for tema in VARIANTES:
        pasta = DIST / f"{tema}-cursors" / "cursors"
        reais = {p.name for p in pasta.iterdir() if not p.is_symlink() and p.suffix != ".png"}
        if reais != {n for _, itens in GRUPOS for n in itens}:
            raise SystemExit("GRUPOS nao corresponde aos cursores de dist/")
        cursores = {}
        for nome in sorted(reais):
            c = {t: [] for t in TAMANHOS}
            for nominal, x, y, im in imagens(pasta / nome):
                if nominal in c:
                    c[nominal].append((png(im), x, y))
                elif nominal == 72 and "grande" not in c:
                    c["grande"] = png(im)
            cursores[nome] = c
        temas[tema] = {"fundos": FUNDOS[tema.split("-")[1]][::-1], "cursores": cursores}
    dados = json.dumps({"temas": temas, "tamanhos": TAMANHOS, "grupos": GRUPOS},
                       ensure_ascii=False)
    saida = RAIZ / "previas" / "cursores.html"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(HTML.replace("__DADOS__", dados))
    print(saida)


if __name__ == "__main__":
    main()
