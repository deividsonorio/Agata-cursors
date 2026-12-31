#!/usr/bin/env python3
"""Valida os temas em dist/: estrutura, pontos de clique, animacoes, atalhos e pacotes."""
import struct
import sys
import tarfile

from build import DIST, QOGIR, TAMANHOS, VARIANTES, configuracao

# Nomes usados pelo CSS e pelos toolkits.
PADRAO = """default context-menu help pointer progress wait cell crosshair text vertical-text
alias copy move no-drop not-allowed grab grabbing all-scroll col-resize row-resize n-resize
e-resize s-resize w-resize ne-resize nw-resize se-resize sw-resize ew-resize ns-resize
nesw-resize nwse-resize zoom-in zoom-out left_ptr xterm hand1 hand2 watch""".split()


def quadros(b):
    magia, cab, _, n = struct.unpack("<4sIII", b[:16])
    assert magia == b"Xcur", "assinatura invalida"
    r, fim = [], cab + 12 * n
    for i in range(n):
        tipo, nominal, pos = struct.unpack_from("<3I", b, cab + 12 * i)
        assert tipo == 0xFFFD0002, "bloco inesperado"
        w, h, x, y, ms = struct.unpack_from("<5I", b, pos + 16)
        pix = b[pos + 36:pos + 36 + 4 * w * h]
        fim = max(fim, pos + 36 + 4 * w * h)
        r.append((nominal, w, h, x, y, ms, pix))
    assert fim == len(b), "tamanho do arquivo nao confere"
    return r


def main():
    erros = []
    reais = sorted(p.stem for p in (QOGIR / "config").glob("*.cursor"))
    for tema in VARIANTES:
        base = DIST / f"{tema}-cursors"
        pasta = base / "cursors"
        for c in reais:
            try:
                q = quadros((pasta / c).read_bytes())
            except (OSError, AssertionError) as e:
                erros.append(f"{tema}/{c}: {e}")
                continue
            esperado = sorted((n, TAMANHOS[n], TAMANHOS[n], x, y, int(ms or 0))
                              for n, x, y, _, ms in configuracao(c))
            obtido = sorted((n, w, h, x, y, ms if len(q) > len(TAMANHOS) else 0)
                            for n, w, h, x, y, ms, _ in q)
            if esperado != obtido:
                erros.append(f"{tema}/{c}: tamanhos, pontos de clique ou tempos diferentes")
            if {n for n, *_ in q} != set(TAMANHOS):
                erros.append(f"{tema}/{c}: faltam tamanhos")
            if any(not any(pix[3::4]) for *_, pix in q):
                erros.append(f"{tema}/{c}: quadro vazio")
        for p in pasta.iterdir():
            if p.is_symlink():
                alvo = pasta / p.readlink()
                if alvo.is_symlink() or not alvo.is_file() or alvo.parent != pasta:
                    erros.append(f"{tema}/{p.name}: atalho indireto ou quebrado")
        if not (pasta / "thumbnail.png").is_file():
            erros.append(f"{tema}: falta a miniatura")
        erros += [f"{tema}: falta {n}" for n in PADRAO if not (pasta / n).is_file()]
        with tarfile.open(DIST / f"{base.name}.tar.xz") as t:
            nomes = {m.name for m in t}
        disco = {str(p.relative_to(DIST)) for p in base.rglob("*")} | {base.name}
        if nomes != disco:
            erros.append(f"{tema}: pacote diferente da pasta")
    print("\n".join(erros) if erros else f"OK: {len(VARIANTES)} temas, {len(reais)} cursores cada")
    sys.exit(bool(erros))


if __name__ == "__main__":
    main()
