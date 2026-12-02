"""
VALIDACIÓN DE INSTALACIÓN DE MEDIDORES — programa MULTIPARADIGMA

Fuentes: SGC (lo digita el operario), fotos de WhatsApp del apuntador y padrón
físico del capataz (ambos transcritos a Excel) y almacén.

  1. Multiparadigma (objetos) → carga las fuentes y valida cada registro al crear el objeto
  2. Funcional                → cruza las fuentes con funciones puras (map, filter, reduce)
  3. Lógico                   → aplica reglas declarativas con kanren
  4. Multiparadigma (objetos) → une todo y exporta el reporte con polimorfismo (Excel y TXT)

Uso:  python main.py
"""
from pathlib import Path
import pandas as pd

from src.modelo import (ReporteApuntador, ReporteSGC, ReporteAlmacen, PadronCapataz,
                        Operario, ExportarExcel, ExportarTxt)
from src import funcional as fn
from src import logico as lg

DATOS = Path("datos")
SALIDA = Path("salida")


def obs(tipo, suministro, detalle, operario=None):
    return {"TIPO": tipo, "SUMINISTRO": suministro, "DETALLE": detalle,
            "OPERARIO": operario}


def procesar(datos=DATOS, hoy=None):
    """Ejecuta el análisis completo y devuelve sus resultados (lo usan main.py y app.py)."""
    # ── 1. MULTIPARADIGMA (objetos): carga y validación al construir objetos ──
    fuentes = [ReporteApuntador(datos / "apuntador.xlsx"),
               ReporteSGC(datos / "sgc.xlsx"),
               ReporteAlmacen(datos / "almacen.xlsx"),
               PadronCapataz(datos / "padron_capataz.xlsx")]
    for f in fuentes:                       # polimorfismo: cada una carga a su manera
        f.cargar()
    ap, sgc, alm, pad = fuentes
    cuad = pd.read_excel(datos / "operarios.xlsx", dtype=str)
    pares_cuadrilla = list(zip(cuad["OPERARIO"], cuad["CAPATAZ"]))

    observaciones = []
    for fuente in (ap, sgc, pad):
        for fila, motivo in fuente.rechazados:
            observaciones.append(obs(f"RECHAZADO {fuente.nombre}", fila["SUMINISTRO"],
                                     motivo, fila["OPERARIO"]))

        observaciones += [obs(f"SERIE NORMALIZADA {fuente.nombre}", s, f'"{orig}" se corrigió a {nueva}')
                          for s, orig, nueva in fuente.corregidos]

    # ── 2. FUNCIONAL: cruces entre fuentes ──
    # los rechazados ya se reportaron: no se cuentan otra vez como faltantes
    rechazados = frozenset(f["SUMINISTRO"] for f, _ in ap.rechazados + sgc.rechazados)
    no_rechazado = lambda s: s not in rechazados
    observaciones += [obs("FALTA EN SGC", s, "Instalado según apuntador")
                      for s in filter(no_rechazado, fn.faltan_en(ap.registros, sgc.registros))]
    en_sgc = fn.por_suministro(sgc.registros)
    observaciones += [obs("SOLO EN SGC", s, "No figura en apuntador", en_sgc[s].operario)
                      for s in filter(no_rechazado, fn.faltan_en(sgc.registros, ap.registros))]
    observaciones += [obs("SERIE DISTINTA", s, f"Apuntador {a} / SGC {b}")
                      for s, a, b in fn.series_distintas(ap.registros, sgc.registros)]
    observaciones += [obs("ACTIVIDAD DISTINTA", s, f"Apuntador {a} / SGC {b}")
                      for s, a, b in fn.actividades_distintas(ap.registros, sgc.registros)]
    # RF15 – padrón físico del capataz contra lo digitado en el SGC
    observaciones += [obs("PADRON: FALTA EN SGC", s, "Anotado por el capataz, no está en el SGC")
                      for s in filter(no_rechazado, fn.faltan_en(pad.registros, sgc.registros))]
    observaciones += [obs("PADRON: SERIE DISTINTA", s, f"Padrón {a} / SGC {b}")
                      for s, a, b in fn.series_distintas(pad.registros, sgc.registros)]
    observaciones += [obs("PADRON: ACTIVIDAD DISTINTA", s, f"Padrón {a} / SGC {b}")
                      for s, a, b in fn.actividades_distintas(pad.registros, sgc.registros)]

    # ── 3. LÓGICO: reglas sobre hechos ──
    lg.cargar_hechos(ap.registros, alm.registros, pares_cuadrilla)
    observaciones += [obs("SERIE DUPLICADA", s1, f"Serie {se} también en {s2}")
                      for s1, s2, se in lg.consultar_duplicadas(ap.registros)]
    observaciones += [obs("SERIE DE OTRO OPERARIO", sm, f"{op} instaló {se} entregada a {du}")
                      for op, sm, se, du in lg.consultar_series_de_otro(ap.registros)]
    observaciones += [obs("SERIE NO ENTREGADA", sm, f"{se} no figura en almacén")
                      for sm, se in lg.consultar_no_entregadas(ap.registros)]
    for o in observaciones:                 # capataz responsable de cada observación
        o["CAPATAZ"] = lg.consultar_capataz(o["SUMINISTRO"], o.pop("OPERARIO")) or "-"

    # RF10 – alertas de series entregadas que no figuran instaladas
    hoy = hoy or max(i.fecha for i in ap.registros)
    alertas = lg.consultar_entregadas_sin_instalar(alm.en_poder, hoy)

    operarios = {op: Operario(op, cap) for op, cap in pares_cuadrilla}
    for i in ap.registros:
        if i.operario in operarios:
            operarios[i.operario].instalaciones.append(i)
    return dict(ap=ap, sgc=sgc, alm=alm, pad=pad, observaciones=observaciones, alertas=alertas,
                operarios=operarios, hoy=hoy)


def main():
    r = procesar()
    ap, sgc, alm, observaciones = r["ap"], r["sgc"], r["alm"], r["observaciones"]

    # ── Resultados en consola ──
    print(f"\nApuntador: {ap.total()} válidos | SGC: {sgc.total()} válidos | "
          f"Padrón: {r['pad'].total()} válidos | Almacén: {alm.total()} series\n")
    print(f"{'OBSERVACIÓN':<32}{'SUMINISTRO':<11}{'CAPATAZ':<15}DETALLE")
    print("─" * 90)
    for o in observaciones:
        print(f"{o['TIPO']:<32}{o['SUMINISTRO']:<11}{o['CAPATAZ']:<15}{o['DETALLE']}")

    print("\nObservaciones por tipo:")
    for tipo, n in fn.conteo_por("TIPO", observaciones).items():
        print(f"  {tipo:<32}{n}")

    print(f"\nAlertas: {len(r['alertas'])} series entregadas sin instalar hace más de 3 días")
    for serie, op, fecha, dias in r["alertas"][:10]:
        print(f"  {serie}  {op:<14} entregada el {fecha:%d/%m/%Y} ({dias} días)")

    print("\nProducción por operario (apuntador):")
    for nombre, op in r["operarios"].items():
        print(f"  {nombre:<14}{op.capataz:<15}{op.produccion()}")

    # ── 4. MULTIPARADIGMA (objetos): exportar con polimorfismo ──
    SALIDA.mkdir(exist_ok=True)
    for exp in (ExportarExcel(), ExportarTxt()):
        print("Generado:", exp.generar(observaciones, SALIDA / "observaciones"))
    alertas = [{"TIPO": "ALERTA SERIE SIN INSTALAR", "SUMINISTRO": "-", "CAPATAZ": "-",
                "DETALLE": f"{s} en poder de {op} desde {f:%d/%m/%Y} ({d} días)"} for s, op, f, d in r["alertas"]]
    print("Generado:", ExportarExcel().generar(alertas, SALIDA / "alertas_almacen"))


if __name__ == "__main__":
    main()
