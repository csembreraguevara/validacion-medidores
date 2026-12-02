"""
Genera datos de PRUEBA (ficticios) para el proyecto.
No contiene datos reales de clientes: suministros 9xxxxxxx, nombres y calles inventados.

Se crean 5 archivos, como en el trabajo real:
  - apuntador.xlsx      : transcripción de las fotos que el apuntador envía por WhatsApp (fuente prioritaria)
  - sgc.xlsx            : lo que el operario digitó en el SGC (Sistema de Gestión Comercial)
  - padron_capataz.xlsx : padrón físico del capataz, digitado
  - almacen.xlsx   : series entregadas por almacén a cada operario, con su fecha de entrega
  - operarios.xlsx : operario -> capataz

Simula ~7 semanas de trabajo (05/10/2026 al 25/11/2026) con 3 cuadrillas,
y siembra errores a propósito para que el programa los detecte.
"""
import random
import datetime as dt
from pathlib import Path
import pandas as pd

random.seed(7)
CARPETA = Path(__file__).parent

CUADRILLAS = {
    "CAPATAZ NORTE":  ["ANA TORRES", "LUIS QUISPE", "JOSE RAMOS", "CARMEN ROJAS"],
    "CAPATAZ SUR":    ["MARIO VEGA", "ROSA CHAVEZ", "PEDRO SALAS", "JULIO PAREDES"],
    "CAPATAZ CENTRO": ["ELENA DIAZ", "RAUL MENDOZA", "SONIA CRUZ", "VICTOR LEON"],
}
OPERARIOS = [op for ops in CUADRILLAS.values() for op in ops]
CALLES = ["CAL LOS PINOS", "AV LAS ACACIAS", "CAL SAN MARTIN", "PSJ LOS OLIVOS",
          "AV EL SOL", "CAL LIMA", "CAL BOLOGNESI", "AV LA PAZ"]
INICIO, FIN = dt.date(2026, 10, 5), dt.date(2026, 11, 25)


def dias_habiles():
    d = INICIO
    while d <= FIN:
        if d.weekday() != 6:          # se trabaja de lunes a sábado
            yield d
        d += dt.timedelta(days=1)


def generar():
    apuntador, sgc, almacen, padron = [], [], [], []
    n_serie, n_sum = 1, 90000001
    # cada cuadrilla trabaja en un grupo de sectores
    sectores = {"CAPATAZ NORTE": range(1, 5), "CAPATAZ SUR": range(5, 9), "CAPATAZ CENTRO": range(9, 13)}
    cap_de = {op: c for c, ops in CUADRILLAS.items() for op in ops}
    pendientes = {op: [] for op in OPERARIOS}       # series en poder del operario

    for dia in dias_habiles():
        for op in OPERARIOS:
            # almacén entrega 5 series por la mañana
            for _ in range(5):
                s = f"FA26{n_serie:06d}"
                n_serie += 1
                almacen.append({"SERIE": s, "OPERARIO": op, "FECHA ENTREGA": dia.strftime("%d/%m/%Y"),
                                "ESTADO": "ENTREGADO"})
                pendientes[op].append(s)
            # instala entre 3 y 5 (A1 más frecuente)
            for _ in range(random.randint(3, 5)):
                if not pendientes[op]:
                    break
                s = pendientes[op].pop(0)
                sector = random.choice(list(sectores[cap_de[op]]))
                fila = {"SUMINISTRO": f"{n_sum:08d}", "SERIE": s,
                        "ACTIVIDAD": random.choices(["A1", "A2", "A3"], [6, 2, 2])[0],
                        "OPERARIO": op, "FECHA": dia.strftime("%d/%m/%Y"), "SECTOR": f"SECTOR {sector:02d}",
                        "DIRECCION": f"{random.choice(CALLES)} {random.randint(100, 999)} - SECTOR {sector:02d}"}
                apuntador.append(fila)
                sgc.append({k: fila[k] for k in ("SUMINISTRO", "SERIE", "ACTIVIDAD", "OPERARIO", "FECHA")})
                padron.append({**{k: fila[k] for k in ("SUMINISTRO", "SERIE", "ACTIVIDAD", "OPERARIO", "FECHA")},
                               "CAPATAZ": cap_de[op]})
                n_sum += 1
            # cada operario devuelve al almacén lo que no usó, salvo algunas series que se quedan
            if random.random() < 0.9:
                pendientes[op] = pendientes[op][-1:] if random.random() < 0.15 else []

    # las series devueltas quedan marcadas como DEVUELTO; las que siguen en poder del operario, ENTREGADO
    en_poder = {s for lst in pendientes.values() for s in lst}
    instaladas = {f["SERIE"] for f in apuntador}
    for a in almacen:
        if a["SERIE"] not in instaladas and a["SERIE"] not in en_poder and random.random() < 0.97:
            a["ESTADO"] = "DEVUELTO"

    # ── Errores sembrados (los mismos tipos que aparecen en la obra) ──
    sgc[2]["SERIE"] = sgc[2]["SERIE"][:-2] + "ÁA"            # 1) serie mal digitada en SGC
    faltante = sgc.pop(5)                                     # 2) instalación no subida al SGC
    sgc.append({"SUMINISTRO": "90099999", "SERIE": apuntador[40]["SERIE"], "ACTIVIDAD": "A1",
                "OPERARIO": "PEDRO SALAS", "FECHA": "25/11/2026"})   # 3) registro solo en SGC
    apuntador[10]["SERIE"] = apuntador[9]["SERIE"]            # 4) misma serie en dos suministros
    apuntador[12]["ACTIVIDAD"] = "A4"                         # 5) actividad inexistente
    otra = next(a["SERIE"] for a in almacen
                if a["OPERARIO"] != apuntador[15]["OPERARIO"] and a["SERIE"] not in instaladas)
    apuntador[15]["SERIE"] = otra                             # 6) serie entregada a otro operario
    apuntador[18]["SERIE"] = "FA26999999"                     # 7) serie que almacén nunca entregó
    sgc[20]["ACTIVIDAD"] = "A3" if sgc[20]["ACTIVIDAD"] != "A3" else "A1"   # 8) actividad distinta
    apuntador[25]["SERIE"] = apuntador[25]["SERIE"].replace("FA", "FA ").lower()  # 9) espacio y minúsculas
    padron[30]["SERIE"] = padron[30]["SERIE"][:-1] + str((int(padron[30]["SERIE"][-1]) + 1) % 10)  # 10) serie del padrón ≠ SGC
    padron[33]["ACTIVIDAD"] = "A2" if padron[33]["ACTIVIDAD"] != "A2" else "A1"  # 11) actividad del padrón ≠ SGC

    pd.DataFrame(apuntador).to_excel(CARPETA / "apuntador.xlsx", index=False)
    pd.DataFrame(sgc).to_excel(CARPETA / "sgc.xlsx", index=False)
    pd.DataFrame(almacen).to_excel(CARPETA / "almacen.xlsx", index=False)
    pd.DataFrame(padron).to_excel(CARPETA / "padron_capataz.xlsx", index=False)
    pd.DataFrame([{"OPERARIO": op, "CAPATAZ": cap}
                  for cap, ops in CUADRILLAS.items() for op in ops]
                 ).to_excel(CARPETA / "operarios.xlsx", index=False)
    print(f"Apuntador: {len(apuntador)} | SGC: {len(sgc)} | Padrón: {len(padron)} | Almacén: {len(almacen)}")
    print(f"(faltante en SGC: {faltante['SUMINISTRO']})")


if __name__ == "__main__":
    generar()
