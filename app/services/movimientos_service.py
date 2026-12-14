"""Servicios de negocio para movimientos financieros (ingresos y gastos)."""
from datetime import date
from decimal import Decimal
import math

from flask import abort
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.ingreso import Ingreso

_MODELOS_MOVIMIENTO = {
    "ingreso": Ingreso,
    "gasto": Gasto,
}


def obtener_modelo_movimiento(tipo: str):
    """Devuelve la clase Ingreso o Gasto según el tipo, o aborta con 404."""
    modelo = _MODELOS_MOVIMIENTO.get(tipo)
    if modelo is None:
        abort(404)
    return modelo


def _validar_categoria_usuario(
    id_usuario: int, id_categoria: int | None, tipo: str, obligatoria: bool
) -> int | None:
    if not id_categoria:
        if obligatoria:
            raise ValueError("Elige una categoría válida.")
        return None
    categoria = db.session.scalar(
        db.select(Categoria).filter_by(
            id_usuario=id_usuario, id_categoria=id_categoria
        )
    )
    if categoria is None or categoria.tipo not in (tipo, "ambos"):
        raise ValueError("La categoría seleccionada no es válida para este movimiento.")
    return categoria.id_categoria


def obtener_movimiento_usuario(id_usuario: int, tipo: str, id_movimiento: int):
    """Obtiene un ingreso o gasto perteneciente al usuario o responde 404."""
    modelo = obtener_modelo_movimiento(tipo)
    movimiento = db.session.scalar(
        db.select(modelo).filter_by(id_usuario=id_usuario).where(
            getattr(modelo, f"id_{tipo}") == id_movimiento
        )
    )
    if movimiento is None:
        abort(404)
    return movimiento


def crear_movimiento(
    id_usuario: int,
    tipo: str,
    valor: Decimal,
    fecha: date,
    id_categoria: int | None,
    descripcion: str | None = None,
):
    """Registra un ingreso o gasto para el usuario."""
    modelo = obtener_modelo_movimiento(tipo)
    categoria_id = _validar_categoria_usuario(
        id_usuario, id_categoria, tipo=tipo, obligatoria=(tipo == "gasto")
    )
    movimiento = modelo(
        id_usuario=id_usuario,
        id_categoria=categoria_id,
        valor=valor,
        fecha=fecha,
        descripcion=(descripcion or "").strip() or None,
    )
    db.session.add(movimiento)
    db.session.commit()
    return movimiento


def actualizar_movimiento(
    movimiento,
    valor: Decimal,
    fecha: date,
    id_categoria: int | None,
    descripcion: str | None = None,
):
    """Actualiza un ingreso o gasto existente."""
    categoria_id = _validar_categoria_usuario(
        movimiento.id_usuario,
        id_categoria,
        tipo=movimiento.TIPO,
        obligatoria=(movimiento.TIPO == "gasto"),
    )
    movimiento.valor = valor
    movimiento.fecha = fecha
    movimiento.id_categoria = categoria_id
    movimiento.descripcion = (descripcion or "").strip() or None
    db.session.commit()
    return movimiento


def eliminar_movimiento(movimiento) -> None:
    """Elimina un ingreso o gasto."""
    db.session.delete(movimiento)
    db.session.commit()


def resumen_saldo_usuario(id_usuario: int) -> dict[str, Decimal]:
    """Calcula ingresos totales, gastos totales y saldo disponible."""
    total_ingresos = db.session.scalar(
        db.select(func.coalesce(func.sum(Ingreso.valor), 0)).filter(
            Ingreso.id_usuario == id_usuario
        )
    )
    total_gastos = db.session.scalar(
        db.select(func.coalesce(func.sum(Gasto.valor), 0)).filter(
            Gasto.id_usuario == id_usuario
        )
    )
    ingresos = Decimal(str(total_ingresos or 0))
    gastos = Decimal(str(total_gastos or 0))
    return {
        "total_ingresos": ingresos,
        "total_gastos": gastos,
        "saldo_disponible": ingresos - gastos,
    }


def _consultar_modelo_filtrado(
    modelo,
    id_usuario: int,
    id_categoria: int | None,
    desde: date | None,
    hasta: date | None,
) -> list:
    consulta = (
        db.select(modelo)
        .options(joinedload(modelo.categoria))
        .filter(modelo.id_usuario == id_usuario)
    )
    if id_categoria:
        consulta = consulta.filter(modelo.id_categoria == id_categoria)
    if desde is not None:
        consulta = consulta.filter(modelo.fecha >= desde)
    if hasta is not None:
        consulta = consulta.filter(modelo.fecha <= hasta)
    return list(db.session.scalars(consulta))


def listar_movimientos_filtrados(
    id_usuario: int,
    tipo: str | None = None,
    id_categoria: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    busqueda: str | None = None,
    pagina: int | None = None,
    por_pagina: int = 20,
) -> dict:
    """Devuelve movimientos unificados ordenados por fecha desc, totales y paginación."""
    if desde and hasta and desde > hasta:
        desde, hasta = hasta, desde

    filas = []
    if tipo in (None, "", "todos", "ingreso"):
        filas.extend(
            _consultar_modelo_filtrado(
                Ingreso, id_usuario, id_categoria, desde, hasta
            )
        )
    if tipo in (None, "", "todos", "gasto"):
        filas.extend(
            _consultar_modelo_filtrado(
                Gasto, id_usuario, id_categoria, desde, hasta
            )
        )

    termino = (busqueda or "").strip().lower()
    movimientos = [
        {
            "id": getattr(m, f"id_{m.TIPO}"),
            "tipo": m.TIPO,
            "valor": Decimal(str(m.valor)),
            "fecha": m.fecha,
            "categoria": m.categoria.nombre if m.categoria else "Sin categoría",
            "descripcion": m.descripcion or "",
        }
        for m in filas
    ]
    if termino:
        movimientos = [
            m
            for m in movimientos
            if termino in m["descripcion"].lower()
            or termino in m["categoria"].lower()
        ]
    movimientos.sort(key=lambda m: (m["fecha"], m["id"]), reverse=True)

    total_ingresos_filtrado = sum(
        (m["valor"] for m in movimientos if m["tipo"] == "ingreso"), Decimal("0")
    )
    total_gastos_filtrado = sum(
        (m["valor"] for m in movimientos if m["tipo"] == "gasto"), Decimal("0")
    )
    total_movimientos = len(movimientos)

    if pagina is not None:
        total_paginas = max(1, math.ceil(total_movimientos / por_pagina))
        pagina_actual = min(max(1, pagina), total_paginas)
        inicio = (pagina_actual - 1) * por_pagina
        movimientos = movimientos[inicio : inicio + por_pagina]
    else:
        total_paginas = 1
        pagina_actual = 1

    return {
        "movimientos": movimientos,
        "desde": desde,
        "hasta": hasta,
        "total_movimientos": total_movimientos,
        "pagina": pagina_actual,
        "total_paginas": total_paginas,
        "total_ingresos_filtrado": total_ingresos_filtrado,
        "total_gastos_filtrado": total_gastos_filtrado,
    }
