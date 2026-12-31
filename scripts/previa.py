#!/usr/bin/env python3
"""Gera docs/<tema>.png a partir dos cursores compilados em dist/."""
import struct

from PIL import Image, ImageDraw, ImageFont

from build import DIST, RAIZ, VARIANTES

FUNDOS = {"Nord": ("#ECEFF4", "#303744"), "Gruvbox": ("#F9F5D7", "#282828")}
COLUNAS, CEL = 12, 100


def imagens(arquivo):
    """Quadros de um Xcursor: (nominal, x, y, imagem)."""
    b = arquivo.read_bytes()
    _, cab, _, n = struct.unpack("<4sIII", b[:16])
    for i in range(n):
        tipo, nominal, pos = struct.unpack_from("<3I", b, cab + 12 * i)
        if tipo != 0xFFFD0002:
            continue
        w, h, x, y = struct.unpack_from("<4I", b, pos + 16)
        im = Image.frombytes("RGBa", (w, h), b[pos + 36:pos + 36 + 4 * w * h], "raw", "BGRa")
        yield nominal, x, y, im.convert("RGBA")


def main():
    (RAIZ / "docs").mkdir(exist_ok=True)
    fonte = ImageFont.load_default(11)
    for tema in VARIANTES:
        pasta = DIST / f"{tema}-cursors" / "cursors"
        reais = sorted(p for p in pasta.iterdir() if not p.is_symlink() and p.suffix != ".png")
        linhas = -(-len(reais) // COLUNAS)
        alto = linhas * (CEL + 16) + 10
        folha = Image.new("RGB", (COLUNAS * CEL, alto * 2))
        d = ImageDraw.Draw(folha)
        fundos = FUNDOS[tema.split("-")[1]]
        for f, (fundo, letra) in enumerate((fundos, fundos[::-1])):
            d.rectangle((0, f * alto, folha.width, (f + 1) * alto), fill=fundo)
            for i, p in enumerate(reais):
                im = next(im for n, _, _, im in imagens(p) if n == 72)
                x, y = i % COLUNAS * CEL, f * alto + i // COLUNAS * (CEL + 16)
                folha.paste(im, (x + 2, y + 2), im)
                d.text((x + CEL / 2, y + CEL + 4), p.name[:17], fill=letra, font=fonte, anchor="mm")
        folha.save(RAIZ / "docs" / f"{tema}.png")


if __name__ == "__main__":
    main()
