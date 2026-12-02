"""
PARADIGMA LÓGICO
Se declaran HECHOS (lo que se sabe) y REGLAS (cuándo algo es un error),
y el motor lógico (kanren, un miniKanren para Python) responde CONSULTAS.
No se dice "cómo" buscar, solo "qué" se cumple.

Equivalente en Prolog: ver reglas.pl

Conceptos aplicados:
  - Hechos y relaciones
  - Variables lógicas y unificación
  - Reglas (conjunción de metas)
  - Consultas con run()
  - Negación por fallo (como \\+ en Prolog)
"""
from kanren import Relation, facts, run, var, lall

# ── Relaciones (predicados) ──
instalo = Relation()      # instalo(Operario, Suministro, Serie)
entregada = Relation()    # entregada(Serie, Operario)   ← almacén
cuadrilla = Relation()    # cuadrilla(Operario, Capataz)


def cargar_hechos(instalaciones, entregas, operarios):
    for rel in (instalo, entregada, cuadrilla):      # base de hechos limpia
        rel.facts.clear()
        rel.index.clear()
    facts(instalo, *[(i.operario, i.suministro, i.serie) for i in instalaciones])
    facts(entregada, *entregas)
    facts(cuadrilla, *operarios)


# ── Reglas ──
def serie_duplicada(s1, s2, serie):
    """La misma serie aparece instalada en dos suministros."""
    return lall(instalo(var(), s1, serie), instalo(var(), s2, serie))


def serie_de_otro(op, suministro, serie, duenio):
    """El operario instaló una serie que almacén entregó a otro."""
    return lall(instalo(op, suministro, serie), entregada(serie, duenio))


def capataz_de(suministro, capataz):
    """El capataz responsable de un suministro, a través del operario."""
    op = var()
    return lall(instalo(op, suministro, var()), cuadrilla(op, capataz))


# ── Consultas ──
def consultar_duplicadas(instalaciones):
    """Consulta la regla con la serie ya conocida (como ?- serie_duplicada(S1, S2, 'FA...') en Prolog):
    así el motor usa el índice y no prueba todas las combinaciones."""
    res = set()
    for i in instalaciones:
        s1, s2 = var(), var()
        res |= {(a, b, i.serie) for a, b in run(0, (s1, s2), serie_duplicada(s1, s2, i.serie)) if a < b}
    return sorted(res)                                       # S1 \= S2


def consultar_series_de_otro(instalaciones):
    res = []
    for i in instalaciones:
        du = var()
        res += [(i.operario, i.suministro, i.serie, d)
                for d in run(0, du, serie_de_otro(i.operario, i.suministro, i.serie, du))
                if d != i.operario]                          # Op \= Dueño
    return sorted(res)


def consultar_no_entregadas(instalaciones):
    """Negación por fallo: si no se puede probar entregada(Serie, _), no fue entregada."""
    return sorted((i.suministro, i.serie) for i in instalaciones
                  if not run(1, var(), entregada(i.serie, var())))


def consultar_entregadas_sin_instalar(en_poder, hoy, dias_max=3):
    """RF10 – Alerta de posible medidor perdido.
    Regla: alerta(Serie, Op) :- en_poder(Serie, Op, F), \\+ instalo(_, _, Serie), dias(F, hoy) > dias_max.
    La negación por fallo dice: si no se puede probar que la serie se instaló, no se instaló."""
    alertas = []
    for serie, op, fecha in en_poder:
        instalada = run(1, var(), instalo(var(), var(), serie))
        dias = (hoy - fecha).days
        if not instalada and dias > dias_max:
            alertas.append((serie, op, fecha, dias))
    return sorted(alertas, key=lambda a: -a[3])


def consultar_capataz(suministro, operario=None):
    """Busca el capataz por el suministro; si no hay hecho, por el operario."""
    c = var()
    res = run(1, c, capataz_de(suministro, c))
    if not res and operario:
        res = run(1, c, cuadrilla(operario, c))
    return res[0] if res else None
