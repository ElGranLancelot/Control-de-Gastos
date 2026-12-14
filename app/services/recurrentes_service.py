"""Servicios de negocio para plantillas de movimientos recurrentes."""
import calendar
from datetime import date, timedelta
from decimal import Decimal

from flask import abort
from sqlalchemy.orm import joinedload

from app.constants import ETIQUETAS_FRECUENCIA_RECURRENTE
from app.extensions import db
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.ingreso import Ingreso
from app.models.recurrente import Recurrente


def avanzar_fecha(fecha_base: date, frecuencia: str) -> date:
    """Calcula la siguiente fecha programada según la frecuencia."""
    if frecuencia == "semanal":
        return fecha_base + timedelta(days=7)
    if frecuencia == "quincenal":
        return fecha_base + timedelta(days=15)

    # Mensual: avanza un mes manteniendo el día ajustado al último día válido
    mes = fecha_base.month + 1
    anio = fecha_base.year
    if mes > 12:
        mes = 1
        anio += 1
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(fecha_base.day, ultimo_dia))


def _validar_categoria_recurrente(
    id_usuario: int, tipo: str, id_categoria: int | None
) -> int | None:
    if not id_categoria:
        if tipo == "gasto":
            raise ValueError("Los gastos recurrentes requieren una categoría.")
        return None
    categoria = db.session.scalar(
        db.select(Categoria).filter_by(
            id_usuario=id_usuario, id_categoria=id_categoria
        )
    )
    if categoria is None or categoria.tipo not in (tipo, "ambos"):
        raise ValueError("La categoría no coincide con el tipo del movimiento.")
    return categoria.id_categoria


def listar_recurrentes_usuario(id_usuario: int) -> list[dict]:
    """Lista las plantillas recurrentes del usuario."""
    hoy = date.today()
    filas = list(
        db.session.scalars(
            db.select(Recurrente)
            .options(joinedload(Recurrente.categoria))
            .filter_by(id_usuario=id_usuario, activo=True)
            .order_by(Recurrente.proxima_fecha.asc(), Recurrente.id_recurrente.desc())
        )
    )
    return [
        {
            "recurrente": r,
            "frecuencia_etiqueta": ETIQUETAS_FRECUENCIA_RECURRENTE.get(
                r.frecuencia, r.frecuencia
            ),
            "vencido": r.proxima_fecha <= hoy,
        }
        for r in filas
    ]


def obtener_recurrente_usuario(id_usuario: int, id_recurrente: int) -> Recurrente:
    """Obtiene una plantilla recurrente del usuario o aborta con 404."""
    rec = db.session.scalar(
        db.select(Recurrente).filter_by(
            id_usuario=id_usuario, id_recurrente=id_recurrente, activo=True
        )
    )
    if rec is None:
        abort(404)
    return rec


def crear_recurrente(
    id_usuario: int,
    tipo: str,
    valor: Decimal,
    frecuencia: str,
    proxima_fecha: date,
    descripcion: str,
    id_categoria: int | None = None,
) -> Recurrente:
    """Crea una plantilla de movimiento recurrente."""
    if tipo not in ("ingreso", "gasto"):
        raise ValueError("Tipo de movimiento inválido.")
    categoria_id = _validar_categoria_recurrente(id_usuario, tipo, id_categoria)

    rec = Recurrente(
        id_usuario=id_usuario,
        tipo=tipo,
        id_categoria=categoria_id,
        valor=valor,
        frecuencia=frecuencia,
        proxima_fecha=proxima_fecha,
        descripcion=descripcion.strip(),
    )
    db.session.add(rec)
    db.session.commit()
    return rec


def aplicar_recurrente(
    recurrente: Recurrente, fecha_aplicacion: date | None = None
):
    """Genera el ingreso/gasto real y avanza la próxima fecha programada."""
    categoria_id = _validar_categoria_recurrente(
        recurrente.id_usuario, recurrente.tipo, recurrente.id_categoria
    )
    fecha_mov = fecha_aplicacion or date.today()
    modelo = Ingreso if recurrente.tipo == "ingreso" else Gasto
    movimiento = modelo(
        id_usuario=recurrente.id_usuario,
        id_categoria=categoria_id,
        valor=recurrente.valor,
        fecha=fecha_mov,
        descripcion=recurrente.descripcion,
    )
    db.session.add(movimiento)
    recurrente.proxima_fecha = avanzar_fecha(
        recurrente.proxima_fecha, recurrente.frecuencia
    )
    db.session.commit()
    return movimiento


def eliminar_recurrente(recurrente: Recurrente) -> None:
    """Elimina una plantilla de movimiento recurrente."""
    db.session.delete(recurrente)
    db.session.commit()
