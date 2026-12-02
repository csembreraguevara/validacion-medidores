"""
MULTIPARADIGMA — componente orientado a objetos
Es la base del enfoque multiparadigma: modela las entidades del problema
(instalaciones, operarios, producción) y las fuentes de datos (SGC, apuntador,
padrón del capataz y almacén). Sobre estos objetos trabajan las funciones puras
(funcional.py) y las reglas (logico.py).

Conceptos aplicados:
  - Clases, constructor, atributos de clase e instancia
  - Encapsulamiento (atributos privados + @property / setter)
  - Métodos de instancia, @classmethod y @staticmethod
  - Sobrecarga de operadores (__eq__, __hash__, __add__, __str__)
  - Clase abstracta e interfaz (abc)
  - Herencia y polimorfismo
"""
from abc import ABC, abstractmethod
import datetime
import pandas as pd


# ─────────────────────────── Entidades ───────────────────────────
class Instalacion:
    ACTIVIDADES = ("A1", "A2", "A3")          # atributo de clase

    def __init__(self, suministro, serie, actividad, operario, fecha="", sector="", direccion=""):
        self.suministro = str(suministro).zfill(8)   # público
        self.operario = operario
        self.fecha = Instalacion.a_fecha(fecha)
        self.sector, self.direccion = sector, direccion
        self._observacion = ""                       # protegido
        self.__serie = None                          # privado
        self.__actividad = None                      # privado
        self.serie = serie                           # pasa por el setter
        self.actividad = actividad

    # --- getters / setters con validación ---
    @property
    def serie(self):
        return self.__serie

    @serie.setter
    def serie(self, valor):
        valor = str(valor).replace(" ", "").upper()     # "fa 26000026" -> "FA26000026"
        if not Instalacion.serie_valida(valor):
            raise ValueError(f"Serie inválida: {valor}")
        self.__serie = valor

    @property
    def actividad(self):
        return self.__actividad

    @actividad.setter
    def actividad(self, valor):
        valor = str(valor).strip().upper()
        if valor not in Instalacion.ACTIVIDADES:
            raise ValueError(f"Actividad inválida: {valor}")
        self.__actividad = valor

    # --- método estático: utilidad sin self ni cls ---
    @staticmethod
    def serie_valida(serie):
        return len(serie) == 10 and serie[:2].isalpha() and serie[:2].isascii() \
            and serie[2:].isdigit()

    @staticmethod
    def a_fecha(valor):
        """'25/11/2026' -> date(2026, 11, 25); vacío -> None."""
        if not valor or str(valor) == "nan":
            return None
        return datetime.datetime.strptime(str(valor)[:10], "%d/%m/%Y").date()

    # --- método de clase: constructor alternativo ---
    @classmethod
    def desde_fila(cls, fila):
        return cls(fila["SUMINISTRO"], fila["SERIE"], fila["ACTIVIDAD"], fila["OPERARIO"],
                   fila.get("FECHA", ""), fila.get("SECTOR", ""), fila.get("DIRECCION", ""))

    # --- sobrecarga de operadores ---
    def __eq__(self, otra):
        return (self.suministro, self.serie) == (otra.suministro, otra.serie)

    def __hash__(self):
        return hash((self.suministro, self.serie))

    def __str__(self):
        return f"{self.suministro} | {self.serie} | {self.actividad} | {self.operario}"

    __repr__ = __str__


class Operario:
    def __init__(self, nombre, capataz):
        self.nombre = nombre.strip().upper()
        self.capataz = capataz
        self.instalaciones = []

    def produccion(self):
        p = Produccion()
        for i in self.instalaciones:
            p = p + Produccion(**{i.actividad.lower(): 1})
        return p


class Produccion:
    def __init__(self, a1=0, a2=0, a3=0):     # valores por defecto
        self.a1, self.a2, self.a3 = a1, a2, a3

    def total(self):
        return self.a1 + self.a2 + self.a3

    def __add__(self, otra):                  # sobrecarga de '+'
        return Produccion(self.a1 + otra.a1, self.a2 + otra.a2, self.a3 + otra.a3)

    def __str__(self):
        return f"A1={self.a1} A2={self.a2} A3={self.a3} Total={self.total()}"


# ───────────────────── Fuentes de datos (abstracta) ─────────────────────
class Fuente(ABC):
    """Clase abstracta: tiene estado y un método común; cargar() es obligatorio."""
    def __init__(self, origen):
        self.origen = origen
        self.registros = []      # objetos Instalacion válidos
        self.rechazados = []     # (fila, motivo) que no pasaron la validación
        self.corregidos = []     # (suministro, serie original, serie normalizada)

    @abstractmethod
    def cargar(self):
        pass

    def _leer_instalaciones(self):
        """Lee un Excel y convierte cada fila en objeto; si falla, la rechaza."""
        for fila in pd.read_excel(self.origen, dtype=str).to_dict("records"):
            try:
                ins = Instalacion.desde_fila(fila)
                if str(fila["SERIE"]).strip() != ins.serie:
                    self.corregidos.append((ins.suministro, fila["SERIE"], ins.serie))
                self.registros.append(ins)
            except ValueError as e:
                self.rechazados.append((fila, str(e)))
        return self

    def total(self):
        return len(self.registros)


class ReporteApuntador(Fuente):
    nombre = "APUNTADOR"
    def cargar(self):
        return self._leer_instalaciones()


class ReporteSGC(Fuente):
    nombre = "SGC"
    def cargar(self):
        return self._leer_instalaciones()


class PadronCapataz(Fuente):
    """Padrón físico del capataz (lista impresa donde anota lo instalado), digitado a Excel."""
    nombre = "PADRON CAPATAZ"
    def cargar(self):
        return self._leer_instalaciones()


class ReporteAlmacen(Fuente):
    """El almacén no tiene instalaciones sino entregas: serie → operario, fecha y estado."""
    nombre = "ALMACEN"
    def cargar(self):
        df = pd.read_excel(self.origen, dtype=str)
        self.registros = list(zip(df["SERIE"], df["OPERARIO"]))
        # series que siguen en poder del operario (no devueltas): (serie, operario, fecha de entrega)
        poder = df[df["ESTADO"] == "ENTREGADO"]
        self.en_poder = list(zip(poder["SERIE"], poder["OPERARIO"],
                                 pd.to_datetime(poder["FECHA ENTREGA"], dayfirst=True).dt.date))
        return self


# ─────────────────────── Salidas (interfaz) ───────────────────────
class Exportable(ABC):
    """Interfaz: solo métodos abstractos, sin estado."""
    @abstractmethod
    def generar(self, observaciones, ruta):
        pass


class ExportarExcel(Exportable):
    def generar(self, observaciones, ruta):
        pd.DataFrame(observaciones).to_excel(f"{ruta}.xlsx", index=False)
        return f"{ruta}.xlsx"


class ExportarTxt(Exportable):
    def generar(self, observaciones, ruta):
        with open(f"{ruta}.txt", "w", encoding="utf-8") as f:
            for o in observaciones:
                f.write(f"{o['TIPO']:<28}{o['SUMINISTRO']:<10}{o['DETALLE']}\n")
        return f"{ruta}.txt"
