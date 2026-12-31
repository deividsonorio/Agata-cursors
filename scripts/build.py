#!/usr/bin/env python3
"""Gera os temas de cursor Agata em dist/ e os pacotes .tar.xz.

Com --nivel, gera temas de teste em comparacao/<nivel>, sem tocar em dist/.

Requer: python3, rsvg-convert (librsvg2-bin) e xcursorgen (x11-apps).
"""
import argparse
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import formas
from seta import FILTRO, NIVEIS, SETA, caminho

RAIZ = Path(__file__).resolve().parent.parent
QOGIR = RAIZ / "src" / "qogir"
DIST = RAIZ / "dist"
NIVEL = "medio"
ALCANCE = 1.6  # suavizacao das setas de redimensionar, em px na grade de 32
CONTORNO = 1.5  # espessura do contorno, em px na grade de 32 (o Qogir usa 1)
TAMANHOS = {18: 24, 24: 32, 32: 48, 48: 64, 64: 72, 72: 96}  # nominal: imagem

VARIANTES = {
    "Agata-Nord-Dark": dict(
        corpo="#2E3440", contorno="#81A1C1", destaque="#81A1C1", verde="#A3BE8C",
        ponto="#ECEFF4",  # miolo das setas de redimensionar; o destaque sumiria no contorno
        amarelo="#EBCB8B", vermelho="#BF616A", laranja="#D08770",
        claro="#ECEFF4", escuro="#2E3440"),
    "Agata-Nord-Light": dict(
        corpo="#ECEFF4", contorno="#2E3440", destaque="#81A1C1", verde="#A3BE8C",
        amarelo="#EBCB8B", vermelho="#BF616A", laranja="#D08770",
        claro="#ECEFF4", escuro="#2E3440"),
    "Agata-Gruvbox-Dark": dict(
        corpo="#282828", contorno="#EBDBB2", destaque="#83A598", verde="#B8BB26",
        amarelo="#FABD2F", vermelho="#FB4934", laranja="#D65D0E",
        claro="#FBF1C7", escuro="#282828"),
    "Agata-Gruvbox-Light": dict(
        corpo="#F9F5D7", contorno="#3C3836", destaque="#458588", verde="#98971A",
        amarelo="#D79921", vermelho="#CC241D", laranja="#D65D0E",
        claro="#FBF1C7", escuro="#282828"),
}

CORPO = "#282a33"
BRANCOS = {"#ffffff", "#fff"}
PAPEIS = {"#5294e2": "destaque", "#4caf50": "verde", "#ffaa07": "amarelo",
          "#ed1515": "vermelho", "#ff2a2a": "vermelho"}
LOGOTIPOS = {"wayland-cursor", "x-cursor"}
CORES_LOGOTIPO = {"#f67400": "laranja", "#ffffff": "claro", "#1a1a1a": "escuro"}
REDIMENSIONAR = {
    "all-scroll", "fleur", "col-resize", "row-resize",
    "size_hor", "size_ver", "size_bdiag", "size_fdiag",
    "left-arrow", "right-arrow", "up-arrow", "down-arrow",
    "left_side", "right_side", "top_side", "bottom_side",
    "top_left_corner", "top_right_corner", "bottom_left_corner", "bottom_right_corner",
}
SETA_QOGIR = ("m 5,5 0.0021,15.231547", "M 4.9609375,4 ", "M 4.9609375,4.734375 ")
SETA_CENTRAL = [(16, 5), (22, 19), (16, 24), (10, 19)]

SVG = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", SVG[1:-1])


def nome(e):
    return e.tag.split("}")[-1]


def estilo(e, prop):
    m = re.search(rf"(?:^|;)\s*{prop}\s*:\s*([^;]+)", e.get("style") or "")
    return (m.group(1) if m else e.get(prop) or "").strip().lower()


def troca(e, prop, cor):
    """Troca a cor onde ela estiver definida: no style ou no atributo."""
    st = e.get("style") or ""
    novo, n = re.subn(rf"((?:^|;)\s*{prop}\s*:\s*)[^;]+", rf"\g<1>{cor}", st)
    if n:
        e.set("style", novo)
    else:
        e.set(prop, cor)


def luz(cor):
    v = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def simbolo(papel, cores):
    """Cor do desenho dentro de um selo: claro no vermelho, senao o mais legivel."""
    if papel == "vermelho":
        return cores["claro"]
    def contraste(c):
        a, b = sorted((luz(c), luz(cores[papel])), reverse=True)
        return (a + 0.05) / (b + 0.05)
    return max((cores["claro"], cores["escuro"]), key=contraste)


def camadas(corpos, destaques, cores):
    """Sombra e contorno comuns a todas as formas, com os preenchimentos por cima."""
    tudo = "".join(f'<path d="{d}"/>' for d in corpos + destaques)
    traco = f'stroke-width="{2 * CONTORNO}" stroke-linejoin="round"'
    s = (f'<g filter="url(#sombra)" opacity="0.35"><g transform="translate(0,0.8)" '
         f'fill="#000" stroke="#000" {traco}>{tudo}</g></g>'
         f'<g fill="{cores["contorno"]}" stroke="{cores["contorno"]}" {traco}>{tudo}</g>')
    s += "".join(f'<path d="{d}" fill="{cores["corpo"]}"/>' for d in corpos)
    s += "".join(f'<path d="{d}" fill="{cores.get("ponto", cores["destaque"])}"/>' for d in destaques)
    return s


def grupo(conteudo):
    return ET.fromstring(f'<g xmlns="{SVG[1:-1]}">{conteudo}</g>')


def seta_nova(cores, pontos=SETA):
    base, lado = NIVEIS[NIVEL]
    return grupo(camadas([caminho(pontos, (0, lado, base, lado))], [], cores))


def documento(conteudo):
    raiz = ET.fromstring(f'<svg xmlns="{SVG[1:-1]}" width="32" height="32" '
                         f'viewBox="0 0 32 32"><defs>{FILTRO}</defs></svg>')
    raiz.append(conteudo)
    return raiz


def redimensionar(raiz, cores):
    """Reconstroi a seta de redimensionar com as quinas de tras suavizadas."""
    corpos, destaques, centros = [], [], []

    def anda(e, m):
        if nome(e) in ("defs", "metadata", "namedview"):
            return
        m = formas.mult(m, formas.transformacao(e.get("transform")))
        cor = estilo(e, "fill")
        if nome(e) == "circle" and cor == "#5294e2":
            x, y = formas.aplica(m, (float(e.get("cx")), float(e.get("cy"))))
            r = float(e.get("r"))
            centros.append((x, y))
            destaques.append(f"M{x - r:.4f},{y:.4f} a{r},{r} 0 1 1 {2 * r},0 "
                             f"a{r},{r} 0 1 1 {-2 * r},0 Z")
        elif nome(e) == "path" and cor in (CORPO, "#5294e2"):
            for pts, curva in formas.subcaminhos(e.get("d")):
                pts = [formas.aplica(m, p) for p in pts]
                if cor == CORPO:
                    corpos.append((pts, curva))
                else:
                    xs, ys = zip(*pts)
                    centros.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
                    destaques.append(formas.poligono(pts))
        for f in e:
            anda(f, m)

    anda(raiz, formas.IDENT)
    if len(centros) != 1 or not any(c for _, c in corpos):
        raise ValueError("seta de redimensionar em formato inesperado")
    # Os subcaminhos so com retas sao as barras das bordas; ficam como estao.
    ds = [formas.suaviza(p, centros[0], ALCANCE) if curva else formas.poligono(p)
          for p, curva in corpos]
    return documento(grupo(camadas(ds, destaques, cores)))


def engrossa(e, cor):
    """Alarga um contorno do Qogir, que ja tem 1 px, ate CONTORNO."""
    largura = 2 * (CONTORNO - 1)
    if estilo(e, "stroke") not in ("", "none"):
        largura += float(estilo(e, "stroke-width") or 1)
    for prop, valor in (("stroke", cor), ("stroke-width", f"{largura:g}"),
                        ("stroke-linejoin", "round")):
        troca(e, prop, valor)


def recolorir(raiz, cores):
    selo = None
    corpo_visto = False  # o que vem depois do corpo e detalhe, nao contorno

    def anda(pai):
        nonlocal selo, corpo_visto
        for e in list(pai):
            if nome(e) in ("defs", "metadata", "namedview"):
                continue
            originais = {estilo(e, "fill"), estilo(e, "stroke")}
            if originais & BRANCOS and not selo and not corpo_visto:
                engrossa(e, "#ffffff")
            if originais & {CORPO, "#ff2a2a"}:
                corpo_visto = True
            for prop in ("fill", "stroke"):
                cor = estilo(e, prop)
                if cor in PAPEIS:
                    troca(e, prop, cores[PAPEIS[cor]])
                    if nome(e) == "circle" or prop == "stroke":
                        selo = PAPEIS[cor]
                elif cor in BRANCOS:
                    troca(e, prop, simbolo(selo, cores) if selo else cores["contorno"])
                elif cor == CORPO:
                    troca(e, prop, cores["corpo"])
            anda(e)

    anda(raiz)


def trocar_seta(raiz, cores):
    """Substitui os tres caminhos da seta do Qogir. Devolve quantas trocou."""
    trocas = 0
    for pai in list(raiz.iter()):
        velhos = [e for e in pai if nome(e) == "path"
                  and (e.get("d") or "").startswith(SETA_QOGIR)]
        if not velhos:
            continue
        if len(velhos) != 3:
            raise ValueError("seta do Qogir em formato inesperado")
        pos = list(pai).index(velhos[0])
        for e in velhos:
            pai.remove(e)
        pai.insert(pos, seta_nova(cores))
        trocas += 1
    if trocas:
        raiz.insert(0, ET.fromstring(f'<defs xmlns="{SVG[1:-1]}">{FILTRO}</defs>'))
    return trocas


def desenha(arquivo, cores):
    """SVG final de um cursor."""
    raiz = ET.parse(arquivo).getroot()
    chave = arquivo.stem
    if chave in REDIMENSIONAR:
        raiz = redimensionar(raiz, cores)
    elif chave == "center_ptr":
        raiz = documento(seta_nova(cores, SETA_CENTRAL))
    elif chave in LOGOTIPOS:
        for e in raiz.iter():
            papel = CORES_LOGOTIPO.get(estilo(e, "fill"))
            if papel:
                troca(e, "fill", cores[papel])
    else:
        recolorir(raiz, cores)
        trocar_seta(raiz, cores)
    return ET.tostring(raiz)


def configuracao(cursor):
    """Linhas de um .cursor do Qogir: (nominal, x, y, quadro, duracao)."""
    linhas = []
    for l in (QOGIR / "config" / f"{cursor}.cursor").read_text().splitlines():
        c = l.split()
        if not c:
            continue
        pasta, png = c[3].split("/")
        imagem = int(pasta.split("x")[0])
        # O nominal vem da imagem: bottom_side repete 24 onde deveria ser 18.
        nominal = next(n for n, i in TAMANHOS.items() if i == imagem)
        linhas.append((nominal, int(c[1]), int(c[2]), png[:-4], c[4] if len(c) > 4 else None))
    return linhas


def atalhos(reais):
    """Atalho -> arquivo final, sem atalhos que apontem para outros atalhos."""
    lista = dict(l.split() for l in (QOGIR / "cursorList").read_text().splitlines() if l.strip())
    final = {}
    for a in lista:
        if a in reais:
            continue
        alvo = a
        while alvo not in reais:
            alvo = lista[alvo]
        final[a] = alvo
    return final


def gera(tema, cores, tmp):
    destino = DIST / f"{tema}-cursors"
    pasta = destino / "cursors"
    pasta.mkdir(parents=True)
    trabalho = tmp / tema
    trabalho.mkdir()
    cursores = sorted(p.stem for p in (QOGIR / "config").glob("*.cursor"))
    linhas = {c: configuracao(c) for c in cursores}
    quadros = sorted({l[3] for ls in linhas.values() for l in ls})

    def rende(q):
        svg = desenha(QOGIR / "svg" / f"{q}.svg", cores)
        (trabalho / f"{q}.svg").write_bytes(svg)
        for px in TAMANHOS.values():
            subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px),
                            "-o", str(trabalho / f"{q}-{px}.png")], input=svg, check=True)

    with ThreadPoolExecutor(os.cpu_count()) as ex:
        list(ex.map(rende, quadros))

    for c in cursores:
        conf = "".join(
            f"{n} {x} {y} {q}-{TAMANHOS[n]}.png{' ' + ms if ms else ''}\n"
            for n, x, y, q, ms in linhas[c])
        subprocess.run(["xcursorgen", "-p", str(trabalho), "-", str(pasta / c)],
                       input=conf.encode(), check=True)
    links = atalhos(set(cursores))
    for a, alvo in links.items():
        (pasta / a).symlink_to(alvo)

    miniatura(pasta / "thumbnail.png", cores)

    titulo = tema.replace("-", " ") + " Cursors"
    (destino / "index.theme").write_text(
        f"[Icon Theme]\nName={titulo}\nComment={titulo}, based on Qogir cursors\n")
    shutil.copy(RAIZ / "LICENSE", destino)
    shutil.copytree(RAIZ / "credits", destino / "credits")
    empacota(destino)
    print(f"{destino.name}: {len(cursores)} cursores, {len(links)} atalhos")


def miniatura(arquivo, cores):
    """Previa que o seletor de temas do Cinnamon procura em cursors/thumbnail.png."""
    svg = desenha(QOGIR / "svg" / "default.svg", cores).decode()
    svg = svg.replace('viewBox="0 0 32 32"', 'viewBox="-1.5 2 24 24"', 1)
    subprocess.run(["rsvg-convert", "-w", "96", "-h", "96", "-o", str(arquivo)],
                   input=svg.encode(), check=True)


def empacota(destino):
    def dono(t):
        t.uid = t.gid = 0
        t.uname = t.gname = "root"
        return t
    itens = sorted(destino.rglob("*"), key=lambda p: (p.is_symlink(), str(p)))
    with tarfile.open(DIST / f"{destino.name}.tar.xz", "w:xz") as t:
        t.add(destino, destino.name, recursive=False, filter=dono)
        for p in itens:  # arquivos primeiro, atalhos depois
            t.add(p, str(p.relative_to(DIST)), recursive=False, filter=dono)


def main():
    global DIST, NIVEL
    ap = argparse.ArgumentParser(description="Gera os temas de cursor Agata.")
    ap.add_argument("--nivel", choices=NIVEIS, help="arredondamento de um tema de teste")
    nivel = ap.parse_args().nivel
    sufixo = ""
    if nivel:
        NIVEL, DIST, sufixo = nivel, RAIZ / "comparacao" / nivel, f"-{nivel.capitalize()}"
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as t:
        for tema, cores in VARIANTES.items():
            gera(tema + sufixo, cores, Path(t))


if __name__ == "__main__":
    main()
