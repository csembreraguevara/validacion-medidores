"""
PARADIGMA FUNCIONAL
Funciones puras: reciben datos y devuelven datos nuevos, sin modificar
los originales ni usar variables globales.

Conceptos aplicados:
  - Funciones puras e inmutabilidad (tuplas, frozenset)
  - Funciones de orden superior: map, filter, reduce, sorted
  - Lambdas y composición de funciones
  - Comprensiones de listas / diccionarios
"""
from functools import reduce


# ── Composición: componer(f, g, h)(x) = h(g(f(x))) ──
def componer(*funciones):
    return lambda x: reduce(lambda acc, f: f(acc), funciones, x)


# ── Transformaciones básicas ──
clave = lambda i: (i.suministro, i.serie)
suministros = lambda regs: frozenset(map(lambda i: i.suministro, regs))
por_suministro = lambda regs: {i.suministro: i for i in regs}


def faltan_en(base, otra):
    """Suministros que están en 'base' pero no en 'otra' (diferencia de conjuntos)."""
    return sorted(suministros(base) - suministros(otra))


def series_distintas(base, otra):
    """Mismo suministro, distinta serie entre dos fuentes."""
    b, o = por_suministro(base), por_suministro(otra)
    comunes = b.keys() & o.keys()
    return sorted(
        map(lambda s: (s, b[s].serie, o[s].serie),
            filter(lambda s: b[s].serie != o[s].serie, comunes)))


def actividades_distintas(base, otra):
    b, o = por_suministro(base), por_suministro(otra)
    return sorted((s, b[s].actividad, o[s].actividad)
                  for s in b.keys() & o.keys()
                  if b[s].actividad != o[s].actividad)


def conteo_por(campo, regs):
    """Cuenta registros (objetos o diccionarios) por un campo, usando reduce."""
    valor = lambda x: x[campo] if isinstance(x, dict) else getattr(x, campo)
    return reduce(lambda acc, x: {**acc, valor(x): acc.get(valor(x), 0) + 1}, regs, {})


def produccion_por_operario(regs):
    """{operario: {A1: n, A2: n, A3: n}} construido de forma funcional."""
    operarios = sorted(set(map(lambda i: i.operario, regs)))
    return {
        op: {a: len(list(filter(lambda i: i.operario == op and i.actividad == a, regs)))
             for a in ("A1", "A2", "A3")}
        for op in operarios
    }


# Pipeline compuesto: de una lista de registros al resumen ordenado por total
resumen_produccion = componer(
    produccion_por_operario,
    lambda d: d.items(),
    lambda items: sorted(items, key=lambda kv: -sum(kv[1].values())),
)
