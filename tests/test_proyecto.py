"""Pruebas unitarias. Ejecutar:  python -m pytest -q"""
import pytest
from src.modelo import Instalacion, Produccion, Fuente
from src import funcional as fn
from src import logico as lg


def ins(sum_, serie, act="A1", op="ANA TORRES"):
    return Instalacion(sum_, serie, act, op)


# ── Multiparadigma: componente orientado a objetos ──
def test_serie_se_normaliza():
    assert ins("1", " fa26090001 ").serie == "FA26090001"

def test_serie_invalida_lanza_error():
    with pytest.raises(ValueError):
        ins("1", "FA260900ÁA")

def test_actividad_invalida_lanza_error():
    with pytest.raises(ValueError):
        ins("1", "FA26090001", "A4")

def test_igualdad_por_suministro_y_serie():
    assert ins("1", "FA26090001", "A1") == ins("1", "FA26090001", "A2")

def test_suma_produccion():
    assert (Produccion(a1=2) + Produccion(1, 1, 1)).total() == 5

def test_clase_abstracta_no_se_instancia():
    with pytest.raises(TypeError):
        Fuente("x.xlsx")


# ── Funcional ──
def test_faltan_en():
    a = [ins("1", "FA26090001"), ins("2", "FA26090002")]
    b = [ins("1", "FA26090001")]
    assert fn.faltan_en(a, b) == ["00000002"]

def test_series_distintas():
    a = [ins("1", "FA26090001")]
    b = [ins("1", "FA26090009")]
    assert fn.series_distintas(a, b) == [("00000001", "FA26090001", "FA26090009")]

def test_padron_capataz_vs_sgc():
    padron = [ins("1", "FA26090001", "A1"), ins("2", "FA26090002", "A2"), ins("3", "FA26090003")]
    sgc = [ins("1", "FA26090001", "A1"), ins("2", "FA26090002", "A3")]
    assert fn.faltan_en(padron, sgc) == ["00000003"]
    assert fn.actividades_distintas(padron, sgc) == [("00000002", "A2", "A3")]

def test_conteo_por_actividad():
    regs = [ins("1", "FA26090001", "A1"), ins("2", "FA26090002", "A1"),
            ins("3", "FA26090003", "A3")]
    assert fn.conteo_por("actividad", regs) == {"A1": 2, "A3": 1}


# ── Lógico ──
def test_reglas_logicas():
    regs = [ins("1", "FA26080001", op="ANA"), ins("2", "FA26080001", op="LUIS"),
            ins("3", "FA26089999", op="LUIS")]
    lg.cargar_hechos(
        regs,
        [("FA26080001", "ANA")],
        [("ANA", "NORTE"), ("LUIS", "NORTE")])
    assert ("00000001", "00000002", "FA26080001") in lg.consultar_duplicadas(regs)
    assert any(r[0] == "LUIS" and r[3] == "ANA" for r in lg.consultar_series_de_otro(regs))
    assert ("00000003", "FA26089999") in lg.consultar_no_entregadas(
        [ins("3", "FA26089999", op="LUIS")])
    assert lg.consultar_capataz("00000003") == "NORTE"


def test_alerta_serie_entregada_sin_instalar():
    import datetime as dt
    lg.cargar_hechos([ins("1", "FA26080001", op="ANA")], [("FA26080001", "ANA"), ("FA26080002", "ANA")], [])
    hoy = dt.date(2026, 11, 25)
    en_poder = [("FA26080001", "ANA", dt.date(2026, 11, 1)),   # instalada: no alerta
                ("FA26080002", "ANA", dt.date(2026, 11, 10)),  # 15 días sin instalar: alerta
                ("FA26080003", "ANA", dt.date(2026, 11, 24))]  # 1 día: todavía no
    alertas = lg.consultar_entregadas_sin_instalar(en_poder, hoy)
    assert [a[0] for a in alertas] == ["FA26080002"]


def test_serie_con_espacio_y_minusculas_se_normaliza():
    assert ins("1", "fa 26090001").serie == "FA26090001"
