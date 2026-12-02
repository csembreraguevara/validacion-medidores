"""
Pantalla de consulta (RF13) — Streamlit.
Reutiliza el mismo análisis multiparadigma de main.py (procesar()).

Uso:  python -m streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import streamlit as st

from main import procesar, DATOS

# Paleta azul (la misma del dashboard real del proyecto)
AZUL_OSCURO, AZUL, CELESTE = "#105FAB", "#097DD5", "#3ABFF0"
px.defaults.color_discrete_sequence = [AZUL_OSCURO, CELESTE, AZUL, "#7CC4F0", "#8A9BB0", "#0B3E73"]
px.defaults.color_continuous_scale = [[0, "#F5FAFF"], [0.5, CELESTE], [1, AZUL_OSCURO]]

META_ENTREGABLE = 2577                     # medidores por entregable (contrato)
ENTREGABLES = {10: "E1 · Oct-26", 11: "E2 · Nov-26", 12: "E3 · Dic-26", 1: "E4 · Ene-27"}

st.set_page_config(page_title="Validación de medidores", layout="wide")


@st.cache_data
def cargar():
    r = procesar()
    inst = pd.DataFrame([dict(SUMINISTRO=i.suministro, SERIE=i.serie, ACTIVIDAD=i.actividad,
                              OPERARIO=i.operario, FECHA=pd.Timestamp(i.fecha), SECTOR=i.sector,
                              DIRECCION=i.direccion) for i in r["ap"].registros])
    cap = {n: o.capataz for n, o in r["operarios"].items()}
    inst["CAPATAZ"] = inst["OPERARIO"].map(cap)
    obs = pd.DataFrame(r["observaciones"])
    alertas = pd.DataFrame(r["alertas"], columns=["SERIE", "OPERARIO", "ENTREGADA", "DÍAS"])
    alertas["CAPATAZ"] = alertas["OPERARIO"].map(cap)
    return inst, obs, alertas, r["hoy"]


inst, obs, alertas, hoy = cargar()

st.title("Validación de instalación de medidores")
st.caption(f"Datos de prueba ficticios · corte al {hoy:%d/%m/%Y}")

with st.container(border=True):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Instalados", f"{len(inst):,}")
    c2.metric("Avance del contrato", f"{len(inst) / (4 * META_ENTREGABLE):.1%}")
    c3.metric("Observaciones", len(obs))
    c4.metric("Series sin instalar (+3 días)", len(alertas))

t_av, t_obs, t_al, t_prod, t_mapa, t_bus = st.tabs(
    ["Avance", "Observaciones", "Alertas de almacén", "Producción", "Mapa por sector", "Búsqueda"])

with t_av:
    ent = (inst.assign(ENTREGABLE=inst["FECHA"].dt.month.map(ENTREGABLES))
               .groupby("ENTREGABLE").size().reindex(ENTREGABLES.values(), fill_value=0)
               .rename("INSTALADOS").reset_index())
    ent["META"] = META_ENTREGABLE
    ent["AVANCE"] = ent["INSTALADOS"] / ent["META"]
    st.subheader("Avance por entregable")
    st.dataframe(ent, hide_index=True, width="stretch",
                 column_config={"AVANCE": st.column_config.ProgressColumn(
                     "AVANCE", format="percent", min_value=0, max_value=1)})

    st.subheader("Curva de avance acumulado")
    curva = inst.groupby("FECHA").size().cumsum().rename("ACUMULADO").reset_index()
    st.plotly_chart(px.line(curva, x="FECHA", y="ACUMULADO", markers=True).update_traces(line_color=AZUL), width="stretch")

with t_obs:
    tipos = st.multiselect("Tipo de observación", sorted(obs["TIPO"].unique()))
    vista = obs[obs["TIPO"].isin(tipos)] if tipos else obs
    st.dataframe(vista, hide_index=True, width="stretch")

with t_al:
    st.write("Series que el almacén entregó, siguen en poder del operario y no figuran instaladas "
             "después de 3 días (posibles medidores perdidos).")
    st.dataframe(alertas, hide_index=True, width="stretch")

with t_prod:
    cap = st.selectbox("Capataz", ["Todos"] + sorted(inst["CAPATAZ"].dropna().unique()))
    base = inst if cap == "Todos" else inst[inst["CAPATAZ"] == cap]
    prod = pd.crosstab(base["OPERARIO"], base["ACTIVIDAD"], margins=True, margins_name="TOTAL")
    st.dataframe(prod, width="stretch")

with t_mapa:
    st.write("Instalaciones por sector y semana: los tonos más oscuros muestran dónde se concentró el trabajo.")
    m = inst.assign(SEMANA=inst["FECHA"].dt.to_period("W").dt.start_time)
    tabla = pd.crosstab(m["SECTOR"], m["SEMANA"])             # columnas en orden de fecha
    tabla.columns = [f"Sem. {d:%d/%m}" for d in tabla.columns]
    st.plotly_chart(px.imshow(tabla, text_auto=True, aspect="auto", color_continuous_scale=[[0, "#F5FAFF"], [0.5, CELESTE], [1, AZUL_OSCURO]]),
                    width="stretch")

with t_bus:
    q = st.text_input("Buscar por suministro, serie o dirección").strip().upper()
    if q:
        res = inst[inst["SUMINISTRO"].str.contains(q) | inst["SERIE"].str.contains(q)
                   | inst["DIRECCION"].str.upper().str.contains(q)]
        st.write(f"{len(res)} resultado(s)")
        st.dataframe(res, hide_index=True, width="stretch")
