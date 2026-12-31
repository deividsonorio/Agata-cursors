"""Leitura de caminhos SVG e suavizacao das quinas das setas de redimensionar."""
import math
import re

IDENT = (1, 0, 0, 1, 0, 0)
PASSOS = 24


def mult(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j,
            a * k + c * l + e, b * k + d * l + f)


def aplica(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


def transformacao(texto):
    m = IDENT
    for nome, args in re.findall(r"(\w+)\s*\(([^)]*)\)", texto or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip())]
        if nome == "matrix":
            n = tuple(v)
        elif nome == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif nome == "scale":
            n = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif nome == "rotate":
            a = math.radians(v[0])
            n = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(v) == 3:
                n = mult(mult((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        else:
            raise ValueError(f"transformacao desconhecida: {nome}")
        m = mult(m, n)
    return m


def _arco(p, rx, ry, rot, grande, sentido, q):
    """Pontos do arco SVG de p a q, sem o inicial."""
    if p == q:
        return []
    f = math.radians(rot)
    cf, sf = math.cos(f), math.sin(f)
    dx, dy = (p[0] - q[0]) / 2, (p[1] - q[1]) / 2
    x, y = cf * dx + sf * dy, -sf * dx + cf * dy
    k = max(1, math.sqrt((x / rx) ** 2 + (y / ry) ** 2))
    rx, ry = rx * k, ry * k
    den = (rx * y) ** 2 + (ry * x) ** 2
    s = math.sqrt(max(0, ((rx * ry) ** 2 - den) / den)) * (-1 if grande == sentido else 1)
    cx, cy = s * rx * y / ry, -s * ry * x / rx
    ox = cf * cx - sf * cy + (p[0] + q[0]) / 2
    oy = sf * cx + cf * cy + (p[1] + q[1]) / 2
    a = math.atan2((y - cy) / ry, (x - cx) / rx)
    b = math.atan2((-y - cy) / ry, (-x - cx) / rx) - a
    if sentido and b < 0:
        b += 2 * math.pi
    if not sentido and b > 0:
        b -= 2 * math.pi
    pts = []
    for i in range(1, PASSOS + 1):
        t = a + b * i / PASSOS
        u, v = rx * math.cos(t), ry * math.sin(t)
        pts.append((ox + cf * u - sf * v, oy + sf * u + cf * v))
    pts[-1] = q
    return pts


def subcaminhos(d):
    """Lista de (pontos, tem_curva); cada subcaminho e tratado como fechado."""
    fichas = re.findall(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    i, cmd, p, ini = 0, None, (0.0, 0.0), (0.0, 0.0)
    saida, atual, curva = [], [], False

    def num():
        nonlocal i
        i += 1
        return float(fichas[i - 1])

    def ponto(rel):
        x, y = num(), num()
        return (p[0] + x, p[1] + y) if rel else (x, y)

    while i < len(fichas):
        if fichas[i].isalpha():
            cmd = fichas[i]
            i += 1
        rel, c = cmd.islower(), cmd.upper()
        if c == "Z":
            p = ini
            continue
        if c == "M":
            if atual:
                saida.append((atual, curva))
            p = ini = ponto(rel)
            atual, curva = [p], False
            cmd = "l" if rel else "L"
            continue
        if c == "L":
            q = ponto(rel)
            atual.append(q)
        elif c == "H":
            q = (num() + (p[0] if rel else 0), p[1])
            atual.append(q)
        elif c == "V":
            q = (p[0], num() + (p[1] if rel else 0))
            atual.append(q)
        elif c == "C":
            a, b, q = ponto(rel), ponto(rel), ponto(rel)
            for k in range(1, PASSOS + 1):
                t = k / PASSOS
                w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
                atual.append(tuple(w[0] * p[j] + w[1] * a[j] + w[2] * b[j] + w[3] * q[j]
                                   for j in (0, 1)))
            curva = True
        elif c == "A":
            rx, ry, rot, g, s = num(), num(), num(), num(), num()
            q = ponto(rel)
            atual += _arco(p, rx, ry, rot, bool(g), bool(s), q)
            curva = True
        else:
            raise ValueError(f"comando nao suportado: {cmd}")
        p = q
    if atual:
        saida.append((atual, curva))
    return [(limpa(pts), cv) for pts, cv in saida]


def limpa(pts):
    r = []
    for p in pts:
        if not r or math.dist(p, r[-1]) > 1e-4:
            r.append(p)
    while len(r) > 1 and math.dist(r[0], r[-1]) <= 1e-4:
        r.pop()
    return r


def poligono(pts):
    return "M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in pts) + " Z"


def suaviza(pts, centro, alcance):
    """Arredonda as quinas convexas, menos a ponta (a mais distante do centro)."""
    n = len(pts)
    area = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(n))
    ponta = max(range(n), key=lambda i: math.dist(pts[i], centro))
    quinas = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        giro = math.atan2((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]),
                          (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]))
        if giro * area > 0 and abs(giro) > math.radians(30):
            quinas.append(i)
    if ponta not in quinas:
        raise ValueError("ponta da seta nao encontrada")
    # Percurso entre quinas vizinhas, para que dois arredondamentos nao se cruzem.
    saida = []
    for k, q in enumerate(quinas):
        prox = quinas[(k + 1) % len(quinas)]
        lado = [pts[(q + j) % n] for j in range((prox - q) % n + 1)]
        total = sum(math.dist(lado[j], lado[j + 1]) for j in range(len(lado) - 1))
        t = min(alcance, total * 0.45)
        ini = 0 if q == ponta else t
        fim = total if prox == ponta else total - t
        saida.append(_trecho(lado, ini, fim))
    d = []
    for k, q in enumerate(quinas):
        trecho = saida[k]
        x, y = trecho[0]
        if k == 0:
            d.append(f"M{x:.4f},{y:.4f}")
        d += [f"L{a:.4f},{b:.4f}" for a, b in trecho[1:]]
        prox = quinas[(k + 1) % len(quinas)]
        if prox != ponta:
            vx, vy = pts[prox]
            x, y = saida[(k + 1) % len(quinas)][0]
            d.append(f"Q{vx:.4f},{vy:.4f} {x:.4f},{y:.4f}")
    return " ".join(d) + " Z"


def _trecho(lado, ini, fim):
    """Parte da linha entre as distancias ini e fim."""
    r, s = [], 0.0
    for a, b in zip(lado, lado[1:]):
        l = math.dist(a, b)
        for alvo in (ini, fim):
            if s <= alvo <= s + l + 1e-9:
                k = min(1, (alvo - s) / l)
                r.append((alvo, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)))
        s += l
        if ini < s < fim:
            r.append((s, b))
    return limpa([p for _, p in sorted(r, key=lambda e: e[0])])
