"""Utilidades de formateo numérico, monetario y de fechas en español (COP)."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Flask

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _a_decimal(valor) -> Decimal:
    if valor is None or valor == "":
        return Decimal("0")
    if isinstance(valor, Decimal):
        return valor
    try:
        return Decimal(str(valor))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def formatear_moneda(valor, decimales: bool | None = None) -> str:
    """Formatea un monto en pesos colombianos: '$ 2.500.000' o '$ 45.500,75'."""
    monto = _a_decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    negativo = monto < 0
    monto_abs = abs(monto)

    entero, _, fraccion = f"{monto_abs:,.2f}".partition(".")
    entero_es = entero.replace(",", ".")

    mostrar_decimales = (fraccion != "00") if decimales is None else decimales
    cuerpo = f"{entero_es},{fraccion}" if mostrar_decimales else entero_es
    return f"- $ {cuerpo}" if negativo else f"$ {cuerpo}"


def formatear_porcentaje(valor, decimales: int = 1) -> str:
    """Formatea un porcentaje con separador decimal en coma: '70,6%'."""
    numero = _a_decimal(valor)
    cuantizado = numero.quantize(Decimal(10) ** -decimales, rounding=ROUND_HALF_UP)
    return f"{cuantizado:.{decimales}f}".replace(".", ",") + "%"


def _a_fecha(valor):
    """Normaliza date/datetime para los filtros de fecha."""
    if isinstance(valor, datetime):
        return valor.date()
    return valor


def formatear_fecha_corta(valor) -> str:
    """2026-11-04 -> '4 nov 2026'."""
    fecha = _a_fecha(valor)
    if not isinstance(fecha, date):
        return ""
    return f"{fecha.day} {MESES[fecha.month - 1][:3]} {fecha.year}"


def formatear_fecha_larga(valor) -> str:
    """2026-11-04 -> 'miércoles 4 de noviembre de 2026'."""
    fecha = _a_fecha(valor)
    if not isinstance(fecha, date):
        return ""
    return f"{DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def registrar_filtros_jinja(app: Flask) -> None:
    """Registra los filtros de formato en Jinja2."""
    app.jinja_env.filters["moneda"] = formatear_moneda
    app.jinja_env.filters["porcentaje"] = formatear_porcentaje
    app.jinja_env.filters["fecha_corta"] = formatear_fecha_corta
    app.jinja_env.filters["fecha_larga"] = formatear_fecha_larga
