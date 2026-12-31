"""Geometria da seta Agata: o poligono do Qogir com a base arredondada."""
import math

# Vertices originais: ponta, canto esquerdo, vertice de baixo, canto direito.
SETA = [(5, 5), (5.0021, 20.231547), (12.486876, 22.462719), (16.031185, 15.502987)]

# Raios (vertice de baixo, cantos laterais), numa grade de 32 px.
NIVEIS = {
    "leve": (2.0, 1.0),
    "medio": (4.0, 2.0),
    "amplo": (6.5, 3.0),
}


def caminho(pontos, raios):
    """Caminho SVG fechado, com um arco de raio raios[i] em cada vertice."""
    n = len(pontos)
    cortes = []
    for i, (x, y) in enumerate(pontos):
        r = raios[i]
        ax, ay = pontos[i - 1]
        bx, by = pontos[(i + 1) % n]
        la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y)
        ua, ub = ((ax - x) / la, (ay - y) / la), ((bx - x) / lb, (by - y) / lb)
        ang = math.acos(ua[0] * ub[0] + ua[1] * ub[1])
        t = r / math.tan(ang / 2) if r else 0
        giro = 1 if ua[0] * ub[1] - ua[1] * ub[0] < 0 else 0
        cortes.append((t, la, r, giro,
                       (x + ua[0] * t, y + ua[1] * t), (x + ub[0] * t, y + ub[1] * t)))
    d = []
    for i, (t, la, r, giro, ini, fim) in enumerate(cortes):
        if t + cortes[i - 1][0] > la + 1e-6:
            raise ValueError(f"raios grandes demais na aresta {i - 1}-{i}")
        d.append(f"{'L' if d else 'M'}{ini[0]:.4f},{ini[1]:.4f}")
        if r:
            d.append(f"A{r},{r} 0 0 {giro} {fim[0]:.4f},{fim[1]:.4f}")
    return " ".join(d) + " Z"


def seta(corpo, contorno, nivel, filtro="sombra", pontos=SETA):
    """Sombra, contorno de 1 px e corpo, todos a partir do mesmo caminho."""
    if nivel is None:
        raios = (0, 0, 0, 0)
    else:
        base, lado = NIVEIS[nivel]
        raios = (0, lado, base, lado)
    d = caminho(pontos, raios)
    traco = 'stroke-width="2" stroke-linejoin="round"'
    return (
        f'<path d="{d}" transform="translate(0,0.734)" fill="#000" stroke="#000" {traco} '
        f'opacity="0.35" filter="url(#{filtro})"/>'
        f'<path d="{d}" fill="{contorno}" stroke="{contorno}" {traco}/>'
        f'<path d="{d}" fill="{corpo}"/>'
    )


FILTRO = ('<filter id="sombra" x="-0.3" y="-0.3" width="1.6" height="1.6" '
          'color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="0.81"/></filter>')
