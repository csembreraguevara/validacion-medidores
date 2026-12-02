# Validación automatizada de instalaciones de medidores
### Programación funcional, lógica y multiparadigma — caso Triveca – EPSEL, Chiclayo

Proyecto final del curso **Lenguajes de Programación** (UTP, sección 20192).
Autor: César Sembrera Guevara.

Hoy la misma instalación queda registrada en cuatro fuentes que no cuadran entre sí:
el **SGC** (Sistema de Gestión Comercial), donde el operario digita la serie y la actividad;
el **padrón físico del capataz**; las **fotos que el apuntador envía por WhatsApp**; y el **almacén**.
La revisión se hace a mano, foto por foto. El sistema recibe esas fuentes en Excel,
las cruza automáticamente, detecta las inconsistencias antes de enviar los entregables
y muestra el avance del proyecto y la producción de los operarios.

> Todos los datos de `datos/` son **ficticios** (suministros 9xxxxxxx, nombres y calles inventados),
> generados por `datos/generar_datos.py`. No contiene información real de clientes.

## Paradigmas aplicados (funcional, lógico y multiparadigma)

| Paradigma | Archivo | Uso en el proyecto |
|---|---|---|
| **Funcional** | `src/funcional.py` | Funciones puras, `map`, `filter`, `reduce`, lambdas, composición y conjuntos inmutables para cruzar las fuentes |
| **Lógico** | `src/logico.py` (kanren) y `src/reglas.pl` (Prolog) | Hechos, reglas, consultas, unificación y negación por fallo para las reglas de control |
| **Multiparadigma** | `src/modelo.py`, `main.py` y `app.py` | Combina objetos (modelo de datos que valida al crear cada registro, clase abstracta `Fuente`, interfaz `Exportable`, polimorfismo) con las funciones puras y las reglas lógicas en un solo flujo y en la pantalla de consulta |

## Requerimientos funcionales y dónde se cumplen

| RF | Qué hace | Dónde |
|---|---|---|
| RF01 | Carga SGC, apuntador, padrón del capataz, almacén y operarios desde Excel | `modelo.py` (`Fuente.cargar`) |
| RF02 | Normaliza la serie y rechaza las que no cumplen FA + 8 dígitos | `Instalacion.serie` (setter) |
| RF03 | Rechaza actividades distintas de A1, A2, A3 | `Instalacion.actividad` (setter) |
| RF04 | Instalaciones que faltan en el SGC | `funcional.faltan_en` |
| RF05 | Registros solo en el SGC | `funcional.faltan_en` |
| RF06 | Serie o actividad distinta entre apuntador y SGC | `funcional.series_distintas`, `actividades_distintas` |
| RF07 | Misma serie en dos suministros | `logico.serie_duplicada` |
| RF08 | Serie instalada por un operario distinto al que la recibió | `logico.serie_de_otro` |
| RF09 | Serie que almacén nunca entregó | `logico.consultar_no_entregadas` (negación por fallo) |
| RF10 | Alerta de series entregadas sin instalar (+3 días) | `logico.consultar_entregadas_sin_instalar` |
| RF11 | Capataz responsable de cada observación | `logico.capataz_de` |
| RF12 | Producción por operario y actividad | `Operario.produccion`, `funcional.produccion_por_operario` |
| RF13 | Avance por entregable, mapa por sector y búsqueda | `app.py` |
| RF14 | Exporta el reporte en Excel y TXT | `ExportarExcel`, `ExportarTxt` |
| RF15 | Padrón del capataz contra SGC: faltantes, serie o actividad distinta | `PadronCapataz` + `funcional.faltan_en`, `series_distintas`, `actividades_distintas` |

## Estructura

```
validacion-medidores/
├── main.py                 # análisis multiparadigma por consola
├── app.py                  # pantalla de consulta (Streamlit)
├── src/
│   ├── modelo.py           # multiparadigma: componente de objetos
│   ├── funcional.py        # funcional
│   ├── logico.py           # lógico con kanren
│   └── reglas.pl           # mismas reglas en Prolog
├── datos/
│   └── generar_datos.py    # crea los Excel de prueba
├── tests/
│   └── test_proyecto.py    # pruebas unitarias (pytest)
├── salida/                 # reportes generados
└── requirements.txt
```

## Cómo ejecutar

```bash
pip install -r requirements.txt
python datos/generar_datos.py     # crea los datos de prueba
python main.py                    # análisis por consola + reportes en salida/
python -m streamlit run app.py    # pantalla de consulta
python -m pytest -q               # pruebas
```

Reglas en Prolog (opcional, requiere SWI-Prolog):

```prolog
?- [src/reglas].
?- serie_duplicada(A, B, S).
?- no_entregada(Sum, S).
?- alerta_perdida(S, Op, Dias).
```

## Resultados con los datos de prueba

- 2,135 instalaciones del apuntador, 2,700 series entregadas por almacén.
- 17 observaciones detectadas (los 11 tipos de error sembrados) y 24 alertas de series sin instalar.
- Salidas: `salida/observaciones.xlsx`, `salida/observaciones.txt`, `salida/alertas_almacen.xlsx`.
