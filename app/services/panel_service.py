"""Servicios de datos agregados para el panel principal."""
from datetime import date
from decimal import Decimal

from sqlalchemy import func

from app.extensions import db
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.ingreso import Ingreso
from app.services.metas_service import listar_metas_usuario
from app.services.movimientos_service import (
    listar_movimientos_filtrados,
    resumen_saldo_usuario,
)
from app.services.presupuestos_service import listar_presupuestos_estado
from app.services.recurrentes_service import listar_recurrentes_usuario

_MESES_CORTOS = (
    "",
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
)


def _rango_mes(fecha_ref: date) -> tuple[date, date]:
    inicio = fecha_ref.replace(day=1)
    if fecha_ref.month == 12:
        return inicio, date(fecha_ref.year + 1, 1, 1)
    return inicio, date(fecha_ref.year, fecha_ref.month + 1, 1)


def _restar_meses(fecha_ref: date, meses: int) -> date:
    indice = fecha_ref.year * 12 + (fecha_ref.month - 1) - meses
    anio, mes_cero = divmod(indice, 12)
    return date(anio, mes_cero + 1, 1)


def _serie_ultimos_6_meses(id_usuario: int, fecha_ref: date) -> list[dict]:
    inicio_ventana = _restar_meses(fecha_ref, 5)
    _, fin_exclusivo = _rango_mes(fecha_ref)

    buckets: dict[tuple[int, int], dict[str, Decimal]] = {}
    orden_meses: list[date] = []
    for offset in range(5, -1, -1):
        primer_dia = _restar_meses(fecha_ref, offset)
        orden_meses.append(primer_dia)
        buckets[(primer_dia.year, primer_dia.month)] = {
            "ingresos": Decimal("0"),
            "gastos": Decimal("0"),
        }

    ingresos = db.session.execute(
        db.select(Ingreso.fecha, Ingreso.valor).filter(
            Ingreso.id_usuario == id_usuario,
            Ingreso.fecha >= inicio_ventana,
            Ingreso.fecha < fin_exclusivo,
        )
    ).all()
    for fecha_ing, valor in ingresos:
        clave = (fecha_ing.year, fecha_ing.month)
        if clave in buckets:
            buckets[clave]["ingresos"] += Decimal(str(valor))

    gastos = db.session.execute(
        db.select(Gasto.fecha, Gasto.valor).filter(
            Gasto.id_usuario == id_usuario,
            Gasto.fecha >= inicio_ventana,
            Gasto.fecha < fin_exclusivo,
        )
    ).all()
    for fecha_gas, valor in gastos:
        clave = (fecha_gas.year, fecha_gas.month)
        if clave in buckets:
            buckets[clave]["gastos"] += Decimal(str(valor))

    serie = []
    for d in orden_meses:
        datos = buckets[(d.year, d.month)]
        serie.append(
            {
                "etiqueta": f"{_MESES_CORTOS[d.month]} {d.year}",
                "ingresos": datos["ingresos"],
                "gastos": datos["gastos"],
                "ingresos_num": float(datos["ingresos"]),
                "gastos_num": float(datos["gastos"]),
            }
        )
    return serie


def obtener_datos_panel(id_usuario: int, hoy: date | None = None) -> dict:
    """Reúne saldo, gastos del mes, serie de 6 meses, alertas, movimientos y metas."""
    fecha_ref = hoy or date.today()
    inicio_mes, fin_mes_exclusivo = _rango_mes(fecha_ref)

    resumen = resumen_saldo_usuario(id_usuario)

    filas_gastos = db.session.execute(
        db.select(Categoria.nombre, func.sum(Gasto.valor).label("total"))
        .join(Gasto, Gasto.id_categoria == Categoria.id_categoria)
        .filter(
            Gasto.id_usuario == id_usuario,
            Gasto.fecha >= inicio_mes,
            Gasto.fecha < fin_mes_exclusivo,
        )
        .group_by(Categoria.id_categoria, Categoria.nombre)
        .order_by(func.sum(Gasto.valor).desc())
    ).all()

    total_gastos_mes = sum(
        (Decimal(str(total or 0)) for _, total in filas_gastos), Decimal("0")
    )
    gastos_mes_por_categoria = [
        {
            "categoria": nombre,
            "total": Decimal(str(total or 0)),
            "total_num": float(total or 0),
            "porcentaje": (
                (Decimal(str(total or 0)) / total_gastos_mes) * Decimal("100")
                if total_gastos_mes > 0
                else Decimal("0")
            ),
        }
        for nombre, total in filas_gastos
    ]

    serie_6_meses = _serie_ultimos_6_meses(id_usuario, fecha_ref)
    movimientos_recientes = listar_movimientos_filtrados(id_usuario)["movimientos"][:5]
    metas_resumen = listar_metas_usuario(id_usuario, hoy=fecha_ref)[:3]
    presupuestos_alerta = [
        p
        for p in listar_presupuestos_estado(id_usuario, hoy=fecha_ref)
        if p["estado"] in ("alerta", "excedido")
    ]
    recurrentes_pendientes = [
        r for r in listar_recurrentes_usuario(id_usuario) if r["vencido"]
    ]

    return {
        "resumen": resumen,
        "total_gastos_mes": total_gastos_mes,
        "gastos_mes_por_categoria": gastos_mes_por_categoria,
        "serie_6_meses": serie_6_meses,
        "chart_data": {
            "gastos_mes": [
                {
                    "categoria": item["categoria"],
                    "total": item["total_num"],
                    "porcentaje": float(round(item["porcentaje"], 1)),
                }
                for item in gastos_mes_por_categoria
            ],
            "serie_6_meses": [
                {
                    "etiqueta": item["etiqueta"],
                    "ingresos": item["ingresos_num"],
                    "gastos": item["gastos_num"],
                }
                for item in serie_6_meses
            ],
        },
        "movimientos_recientes": movimientos_recientes,
        "metas_resumen": metas_resumen,
        "presupuestos_alerta": presupuestos_alerta,
        "recurrentes_pendientes": recurrentes_pendientes,
    }
