"""Servicios de negocio para presupuestos mensuales por categoría."""
from datetime import date
from decimal import Decimal

from flask import abort
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.presupuesto import Presupuesto


def _rango_mes(fecha_ref: date) -> tuple[date, date]:
    inicio = fecha_ref.replace(day=1)
    if fecha_ref.month == 12:
        return inicio, date(fecha_ref.year + 1, 1, 1)
    return inicio, date(fecha_ref.year, fecha_ref.month + 1, 1)


def listar_presupuestos_estado(
    id_usuario: int, hoy: date | None = None
) -> list[dict]:
    """Lista los presupuestos del usuario con su consumo del mes actual."""
    fecha_ref = hoy or date.today()
    inicio_mes, fin_mes_exclusivo = _rango_mes(fecha_ref)

    gastos_mes = dict(
        db.session.execute(
            db.select(Gasto.id_categoria, func.sum(Gasto.valor))
            .filter(
                Gasto.id_usuario == id_usuario,
                Gasto.fecha >= inicio_mes,
                Gasto.fecha < fin_mes_exclusivo,
            )
            .group_by(Gasto.id_categoria)
        ).all()
    )

    presupuestos = list(
        db.session.scalars(
            db.select(Presupuesto)
            .options(joinedload(Presupuesto.categoria))
            .join(Categoria, Presupuesto.id_categoria == Categoria.id_categoria)
            .filter(Presupuesto.id_usuario == id_usuario)
            .order_by(Categoria.nombre.asc())
        )
    )

    resultado = []
    for p in presupuestos:
        limite = Decimal(str(p.limite_mensual))
        gastado = Decimal(str(gastos_mes.get(p.id_categoria) or 0))
        porcentaje = (
            (gastado / limite) * Decimal("100") if limite > 0 else Decimal("0")
        )
        barra_pct = min(Decimal("100"), porcentaje)
        if porcentaje >= 100:
            estado = "excedido"
        elif porcentaje >= 80:
            estado = "alerta"
        else:
            estado = "ok"

        resultado.append(
            {
                "presupuesto": p,
                "categoria": p.categoria,
                "limite": limite,
                "gastado": gastado,
                "restante": max(Decimal("0"), limite - gastado),
                "exceso": max(Decimal("0"), gastado - limite),
                "porcentaje": porcentaje,
                "barra_pct": barra_pct,
                "estado": estado,
            }
        )
    return resultado


def guardar_presupuesto(
    id_usuario: int, id_categoria: int, limite_mensual: Decimal
) -> Presupuesto:
    """Crea o actualiza el presupuesto mensual de una categoría de gasto."""
    categoria = db.session.scalar(
        db.select(Categoria).filter_by(
            id_usuario=id_usuario, id_categoria=id_categoria
        )
    )
    if categoria is None or categoria.tipo not in ("gasto", "ambos"):
        raise ValueError("Elige una categoría válida de gastos.")

    presupuesto = db.session.scalar(
        db.select(Presupuesto).filter_by(
            id_usuario=id_usuario, id_categoria=id_categoria
        )
    )
    if presupuesto is None:
        presupuesto = Presupuesto(
            id_usuario=id_usuario,
            id_categoria=id_categoria,
            limite_mensual=limite_mensual,
        )
        db.session.add(presupuesto)
    else:
        presupuesto.limite_mensual = limite_mensual

    db.session.commit()
    return presupuesto


def eliminar_presupuesto_usuario(id_usuario: int, id_presupuesto: int) -> None:
    """Elimina un presupuesto perteneciente al usuario o responde 404."""
    presupuesto = db.session.scalar(
        db.select(Presupuesto).filter_by(
            id_usuario=id_usuario, id_presupuesto=id_presupuesto
        )
    )
    if presupuesto is None:
        abort(404)
    db.session.delete(presupuesto)
    db.session.commit()
