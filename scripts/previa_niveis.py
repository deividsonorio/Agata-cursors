#!/usr/bin/env python3
"""Gera previas/niveis.png: a seta original e os tres niveis de arredondamento."""
import subprocess
from pathlib import Path

from seta import FILTRO, seta

RAIZ = Path(__file__).resolve().parent.parent
NORD = ("#2E3440", "#ECEFF4", "#A3BE8C")
PALETAS = [
    ("Nord-Dark", "#2E3440", "#ECEFF4"),
    ("Nord-Light", "#ECEFF4", "#2E3440"),
    ("Gruvbox-Dark", "#282828", "#EBDBB2"),
    ("Gruvbox-Light", "#F9F5D7", "#3C3836"),
]
COLUNAS = [("Original", None), ("1. Leve", "leve"), ("2. Médio", "medio"), ("3. Amplo", "amplo")]
L = 300  # largura da coluna


def em(x, y, escala, conteudo):
    return f'<g transform="translate({x},{y}) scale({escala})">{conteudo}</g>'


def texto(x, y, t, cor, tam=20):
    return (f'<text x="{x}" y="{y}" fill="{cor}" font-family="sans-serif" '
            f'font-size="{tam}" text-anchor="middle">{t}</text>')


def faixa(y, fundo, letra):
    s = [f'<rect y="{y}" width="{4 * L}" height="480" fill="{fundo}"/>']
    corpo, contorno, verde = NORD
    for i, (nome, nivel) in enumerate(COLUNAS):
        x = i * L
        desenho = seta(corpo, contorno, nivel)
        s.append(texto(x + L / 2, y + 40, nome, letra, 24))
        # A seta ocupa x 4-17 e y 4-23.5 na grade de 32.
        s.append(em(x + L / 2 - 10.5 * 12, y + 20, 12, desenho))
        cx = x + 35
        for px in (24, 32, 48):
            s.append(em(cx, y + 345, px / 32, desenho))
            cx += px + 6
        copiar = desenho + (
            f'<circle cx="23.5" cy="23.5" r="6.5" fill="{verde}"/>'
            f'<path d="M23,20v3h-3v1h3v3h1v-3h3v-1h-3v-3z" fill="{corpo}"/>')
        s.append(em(cx + 10, y + 335, 2, copiar))
        s.append(texto(x + L / 2, y + 435, "24, 32 e 48 px · copiar", letra, 15))
    return "".join(s)


def main():
    altura = 960 + 250
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{4 * L}" height="{altura}">'
         f'<defs>{FILTRO}</defs>',
         faixa(0, "#ECEFF4", "#2E3440"), faixa(480, "#303744", "#ECEFF4"),
         f'<rect y="960" width="{4 * L}" height="250" fill="#8a8f98"/>']
    for i, (nome, corpo, contorno) in enumerate(PALETAS):
        s.append(em(i * L + L / 2 - 10.5 * 7, 970, 7, seta(corpo, contorno, "medio")))
        s.append(texto(i * L + L / 2, 1190, nome + " (médio)", "#1b1e25", 18))
    s.append("</svg>")
    destino = RAIZ / "previas"
    destino.mkdir(exist_ok=True)
    saida = destino / "niveis.png"
    subprocess.run(["rsvg-convert", "-o", str(saida)], input="".join(s).encode(), check=True)
    print(saida)


if __name__ == "__main__":
    main()
