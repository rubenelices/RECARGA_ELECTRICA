"""Segundo método exacto para el ELRP-TWPR con el objetivo de distancia: enumerar rutas y elegir las mejores.

El modelo compacto (6)-(24) no llega a cerrar con 12 clientes. Aquí el problema se parte en dos:

1. Se enumeran las rutas posibles con un algoritmo de etiquetas, y de cada grupo de clientes y cada conjunto de
   cargadores usados se guarda solo la más corta.
2. Un modelo pequeño de partición de conjuntos elige qué rutas se hacen y qué cargadores se instalan.

Es la descomposición en la que se basan los métodos exactos de ramificación y precio (Desaulniers et al., 2016),
pero con todas las rutas a la vez en lugar de generarlas poco a poco.

Etiqueta de una ruta a medias. Como todos los cargadores tienen la misma potencia, para cada hora de salida T la
batería máxima posible es min(tope, base + (T - hora) / r), con T >= hora. Bastan esos tres números (hora, base y
tope), y la recarga parcial se decide sola: se añade tiempo de carga solo cuando la batería lo necesita.
Con recarga completa, base = tope.
"""
import math
import time
from collections import defaultdict
from itertools import combinations

import highspy

from elrp_twpr import parametros_derivados

EPS = 1e-9


class Enumerador:
    def __init__(self, inst, sitios=None, completa=False, max_cargadores=3, cota_sup=math.inf):
        self.inst, self.completa, self.kmax = inst, completa, max_cargadores
        self.o, self.r, self.v = parametros_derivados(inst)
        self.Q, self.F, self.l0 = inst["Q"], inst["F"], inst["horizonte"][1]
        self.cli, self.n = inst["clientes"], len(inst["clientes"])
        puntos = self.cli + inst["estaciones"]
        self.ids = [p["id"] for p in puntos]
        self.dep = len(puntos)
        xy = [(p["x"], p["y"]) for p in puntos] + [tuple(inst["deposito"])]
        self.d = [[math.hypot(a[0] - b[0], a[1] - b[1]) for b in xy] for a in xy]
        self.sitios = [k for k, i in enumerate(self.ids) if sitios is None or i in sitios]
        self.m = inst["N_UB"]
        self._grupos(cota_sup)

    def _grupos(self, cota_sup):
        """Grupos de clientes que puede llevar una furgoneta y longitud máxima útil de su ruta.

        Con m furgonetas, un grupo con poca demanda deja a las otras más de lo que pueden llevar. Y si la ruta es
        tan larga que, aun con las otras lo más cortas posible, se supera una solución conocida, tampoco sirve."""
        n, p = self.n, [c["p"] for c in self.cli]
        todo, total = (1 << n) - 1, sum(p)
        self.dem = [sum(p[i] for i in range(n) if s >> i & 1) for s in range(todo + 1)]
        # viajante sin batería ni horarios (Held-Karp): cota inferior de la longitud de cada grupo
        hk = {}
        for s in range(1, todo + 1):
            if self.dem[s] > self.F:
                continue
            for j in range(n):
                if s >> j & 1:
                    q = s ^ (1 << j)
                    hk[s, j] = self.d[self.dep][j] if not q else min(
                        hk[q, i] + self.d[i][j] for i in range(n) if q >> i & 1)
        self.tsp = {s: min(hk[s, j] + self.d[j][self.dep] for j in range(n) if s >> j & 1)
                    for s in range(1, todo + 1) if self.dem[s] <= self.F}
        mejor = {1: dict(self.tsp)}                         # mejor[k][s]: cubrir s con k rutas como mucho
        for k in range(2, self.m):
            ant, act = mejor[k - 1], dict(mejor[k - 1])
            for s in range(1, todo + 1):
                if self.dem[s] > k * self.F:
                    continue
                sub, b = (s - 1) & s, act.get(s, math.inf)
                while sub:
                    if sub in self.tsp and (s ^ sub) in ant:
                        b = min(b, self.tsp[sub] + ant[s ^ sub])
                    sub = (sub - 1) & s
                if b < math.inf:
                    act[s] = b
            mejor[k] = act
        self.lmax, self.otras = {}, {}
        for s in self.tsp:
            resto = todo ^ s
            otras = 0 if not resto else mejor[self.m - 1].get(resto, math.inf) if self.m > 1 else math.inf
            if otras < math.inf and self.tsp[s] + otras <= cota_sup + 1e-6:
                self.otras[s] = otras
                self.lmax[s] = cota_sup - otras if cota_sup < math.inf else math.inf
        self.lext = defaultdict(lambda: -1.0)               # lo mismo para un grupo que aún puede crecer
        for s, l in self.lmax.items():
            sub = s
            while True:
                self.lext[sub] = max(self.lext[sub], l)
                if not sub:
                    break
                sub = (sub - 1) & s

    def _viajar(self, h, b, t, i, j):
        g = self.o * self.d[i][j]
        h, b, t = h + self.d[i][j] / self.v, b - g, t - g
        if t < -EPS:
            return None
        if b < 0:                                           # hay que haber cargado antes lo que falta
            h, b = h - b * self.r, 0.0
        return h, b, t

    def _parar(self, h, b, t, e, l, s, cargar):
        if h < e:
            b, h = min(t, b + (e - h) / self.r), e
        if h > l + 1e-6:
            return None
        if not cargar:
            return h + s, b, min(t, b + (l - h) / self.r)
        if self.completa:
            return h + max(s, (self.Q - b) * self.r), self.Q, self.Q
        return h + s, min(self.Q, b + s / self.r), self.Q

    def enumerar(self):
        """Devuelve {grupo: {cargadores usados: (distancia, paradas)}} con las rutas no dominadas."""
        dep, d = self.dep, self.d
        rutas = defaultdict(dict)
        nivel = {(0, dep, frozenset()): [(0.0, 0.0, self.Q, self.Q, ())]}
        self.etiquetas, vistas = 0, {}
        while nivel:                                        # cada nivel añade una parada
            sig = defaultdict(list)
            for (s, i, W), lista in nivel.items():
                for dist, h, b, t, sec in lista:
                    self.etiquetas += 1
                    if s in self.lmax:
                        fin = self._viajar(h, b, t, i, dep)
                        largo = dist + d[i][dep]
                        if fin and fin[0] <= self.l0 + 1e-6 and largo <= self.lmax[s] + 1e-6:
                            if largo < rutas[s].get(W, (math.inf,))[0] - EPS:
                                rutas[s][W] = (largo, sec)
                    opciones = [(j, True) for j in range(self.n) if not s >> j & 1]
                    # Desvío a un cargador sin entregar nada allí. Se permite también desde el depósito y con la
                    # batería llena: cargar antes de un cliente que obliga a esperar puede ahorrar tiempo después.
                    opciones += [(j, False) for j in self.sitios if j != i]
                    for j, entrega in opciones:
                        s2 = s | 1 << j if entrega else s
                        nd = dist + d[i][j]
                        if nd + d[j][dep] > self.lext[s2] + 1e-6:
                            continue
                        via = self._viajar(h, b, t, i, j)
                        if not via or via[0] > self.l0:
                            continue
                        c = self.cli[j] if entrega else dict(e=0, l=self.l0, s=0)
                        for cargar in ((False, True) if entrega and j in self.sitios else (not entrega,)):
                            W2 = W | {j} if cargar else W
                            if len(W2) > self.kmax:
                                continue
                            est = self._parar(*via, c["e"], c["l"], c["s"], cargar)
                            if est and est[0] + d[j][dep] / self.v <= self.l0 + 1e-6:
                                n = (nd, *est, sec + ((j, entrega, cargar),))
                                if self._nueva(vistas, s2, j, W2, n):
                                    sig[s2, j, W2].append(n)
            nivel = sig
        return {s: self._no_dominadas(r) for s, r in rutas.items() if r}

    @staticmethod
    def _nueva(vistas, s, j, W, n):
        """Falso si otra etiqueta del mismo grupo y lugar, con los mismos cargadores o menos, es igual o mejor en todo."""
        for k in range(len(W) + 1):
            for W2 in combinations(sorted(W), k):
                for a in vistas.get((s, j, frozenset(W2)), ()):
                    if a[0] <= n[0] + EPS and a[1] <= n[1] + EPS and a[2] >= n[2] - EPS and a[3] >= n[3] - EPS:
                        return False
        lista = vistas.setdefault((s, j, W), [])
        lista[:] = [a for a in lista if not (n[0] <= a[0] and n[1] <= a[1] and n[2] >= a[2] and n[3] >= a[3])]
        lista.append(n)
        return True

    @staticmethod
    def _no_dominadas(rutas):
        return {W: x for W, x in rutas.items()
                if not any(W2 < W and y[0] <= x[0] + EPS for W2, y in rutas.items())}


def elegir(en, rutas, o_ub, obligadas=None):
    """Partición de conjuntos: cada cliente en una ruta, hasta m rutas y hasta o_ub cargadores."""
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("mip_rel_gap", 0.0)
    col = [(s, W, dist, sec) for s, r in rutas.items() for W, (dist, sec) in r.items() if len(W) <= o_ub]
    if not col:
        return None
    z = [h.addBinary() for _ in col]
    y = {k: h.addBinary() for k in en.sitios}
    for i in range(en.n):
        en_i = [z[c] for c, x in enumerate(col) if x[0] >> i & 1]
        if not en_i:
            return None
        h.addConstr(h.qsum(en_i) == 1)
    h.addConstr(h.qsum(z) <= en.m)
    h.addConstr(h.qsum(list(y.values())) <= o_ub)
    for c, x in enumerate(col):
        for k in x[1]:
            h.addConstr(z[c] <= y[k])
    for k in obligadas or ():                                   # p. ej. el cargador del depósito (S0)
        h.addConstr(y[k] >= 1)
    # Muchas redes empatan. Un peso mínimo por sitio elige siempre la misma, sea cual sea la versión del solucionador.
    h.minimize(h.qsum([x[2] * z[c] for c, x in enumerate(col)]) + h.qsum([1e-5 * (k + 1) * y[k] for k in en.sitios]))
    if h.modelStatusToString(h.getModelStatus()) != "Optimal":
        return None
    return [x for c, x in enumerate(col) if h.val(z[c]) > 0.5]


def resolver_por_rutas(inst, o_ub, sitios=None, completa=False, obligados=()):
    """Óptimo con o_ub cargadores como mucho. Las rutas salen con los nombres de vértice de elrp_twpr.resolver.

    Se busca primero entre soluciones poco más largas que la de una flota sin límite de batería ni horarios, y se
    sube el límite hasta encontrar una. Si una solución cabe en el límite, es la óptima: no se ha descartado
    ninguna ruta que forme parte de otra mejor."""
    t0, etiquetas = time.perf_counter(), 0
    base = cota_sin_bateria(inst)
    for factor in (1.02, 1.05, 1.1, 1.2, 1.4, math.inf):
        en = Enumerador(inst, sitios, completa, o_ub, base * factor)
        rutas = en.enumerar()
        etiquetas += en.etiquetas
        sel = elegir(en, rutas, o_ub, [en.ids.index(i) for i in obligados if i in en.ids and en.ids.index(i) in en.sitios])
        if sel is not None and sum(x[2] for x in sel) <= base * factor + 1e-6:
            break
    res = dict(estado="infactible", etiquetas=etiquetas, tiempo_s=round(time.perf_counter() - t0, 2))
    if sel is None:
        return res
    visitas, secuencias, cargan = defaultdict(int), [], set()
    for _, W, _, sec in sel:
        ids = ["D0"]
        for j, entrega, _ in sec:
            if entrega:
                ids.append(en.ids[j])
            else:                                           # estación: el original y luego copias; cliente: copias
                visitas[j] += 1
                m = visitas[j] - (1 if j >= en.n else 0)
                ids.append(en.ids[j] + ("" if m == 0 else "'" + ("" if m == 1 else str(m))))
        secuencias.append(ids + ["D1"])
        cargan |= {en.ids[j] for j in W}
    res.update(estado="optimo", distancia=sum(x[2] for x in sel), rutas=secuencias, cargadores=sorted(cargan),
               rutas_enumeradas=sum(map(len, rutas.values())))
    return res


def redes_optimas(inst, o_ub, sitios=None):
    """Todos los conjuntos de cargadores, con los justos, que permiten alcanzar la distancia óptima."""
    optimo = resolver_por_rutas(inst, o_ub, sitios)["distancia"]
    en = Enumerador(inst, sitios, False, o_ub, optimo)
    rutas, todo, redes = en.enumerar(), (1 << en.n) - 1, set()

    def completar(falta, quedan, dist, red):
        if not falta:
            if dist <= optimo + 1e-6:
                redes.add(red)
            return
        primero = falta & -falta
        for s, r in rutas.items():
            if quedan and s & primero and not s & ~falta:
                for W, (d, _) in r.items():
                    if dist + d <= optimo + 1e-6 and len(red | W) <= o_ub:
                        completar(falta ^ s, quedan - 1, dist + d, red | W)

    completar(todo, en.m, 0.0, frozenset())
    return sorted(sorted((en.ids[k] for k in r), key=en.ids.index) for r in redes if not any(q < r for q in redes))


def cota_sin_bateria(inst):
    """Distancia mínima de la flota si no hubiera ni batería ni horarios."""
    en = Enumerador(inst)
    return min(en.tsp[s] + en.otras[s] for s in en.lmax)
