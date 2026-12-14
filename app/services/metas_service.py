"""Servicios de negocio para metas de ahorro, aportes y recordatorios."""
from datetime import date
from decimal import Decimal
import math

from flask import abort
from sqlalchemy.orm import joinedload

from app.constants import ETIQUETAS_FRECUENCIA_META
from app.extensions import db
from app.models.gasto import Gasto
from app.models.meta import Aporte, Meta
from app.services.categorias_service import obtener_o_crear_categoria_ahorro


class MetaCompletadaError(Exception):
    """Se lanza al intentar aportar a una meta ya completada."""


def _contar_periodos_transcurridos(
    fecha_inicio: date, frecuencia: str, hoy: date
) -> int:
    if hoy < fecha_inicio:
        return 0
    if frecuencia == "diaria":
        return (hoy - fecha_inicio).days + 1
    if frecuencia == "semanal":
        return ((hoy - fecha_inicio).days // 7) + 1
    # Mensual
    meses = (hoy.year - fecha_inicio.year) * 12 + (hoy.month - fecha_inicio.month)
    return meses + (1 if hoy.day >= fecha_inicio.day else 0)


def calcular_estado_meta(meta: Meta, hoy: date | None = None) -> dict:
    """Calcula progreso, cuotas estimadas y monto atrasado de una meta."""
    fecha_ref = hoy or date.today()
    objetivo = Decimal(str(meta.valor_objetivo))
    cuota = Decimal(str(meta.valor_cuota))
    total_aportado = sum(
        (Decimal(str(a.valor)) for a in meta.aportes), Decimal("0")
    )

    completada = total_aportado >= objetivo
    faltante = max(Decimal("0"), objetivo - total_aportado)
    if objetivo > 0:
        progreso_pct = min(
            Decimal("100"), (total_aportado / objetivo) * Decimal("100")
        )
    else:
        progreso_pct = Decimal("0")

    cuotas_totales = math.ceil(objetivo / cuota) if cuota > 0 else 0
    periodos_esperados = _contar_periodos_transcurridos(
        meta.fecha_inicio, meta.frecuencia, fecha_ref
    )
    esperado_hasta_hoy = min(objetivo, cuota * periodos_esperados)
    monto_atrasado = (
        Decimal("0")
        if completada
        else max(Decimal("0"), esperado_hasta_hoy - total_aportado)
    )

    return {
        "meta": meta,
        "objetivo": objetivo,
        "cuota": cuota,
        "total_aportado": total_aportado,
        "faltante": faltante,
        "progreso_pct": progreso_pct,
        "completada": completada,
        "cuotas_totales": cuotas_totales,
        "frecuencia_etiqueta": ETIQUETAS_FRECUENCIA_META.get(
            meta.frecuencia, meta.frecuencia
        ),
        "monto_atrasado": monto_atrasado,
        "atrasada": monto_atrasado > 0,
    }


def listar_metas_usuario(id_usuario: int, hoy: date | None = None) -> list[dict]:
    """Lista todas las metas de un usuario con su estado calculado."""
    metas = list(
        db.session.scalars(
            db.select(Meta)
            .options(joinedload(Meta.aportes))
            .filter_by(id_usuario=id_usuario)
            .order_by(Meta.fecha_creacion.desc(), Meta.id_meta.desc())
        ).unique()
    )
    return [calcular_estado_meta(meta, hoy=hoy) for meta in metas]


def obtener_meta_usuario(id_usuario: int, id_meta: int) -> Meta:
    """Obtiene una meta del usuario o aborta con 404."""
    meta = db.session.scalar(
        db.select(Meta)
        .options(joinedload(Meta.aportes))
        .filter_by(id_usuario=id_usuario, id_meta=id_meta)
    )
    if meta is None:
        abort(404)
    return meta


def crear_meta(
    id_usuario: int,
    nombre: str,
    valor_objetivo: Decimal,
    frecuencia: str,
    valor_cuota: Decimal,
    fecha_inicio: date,
) -> Meta:
    """Crea una nueva meta de ahorro."""
    meta = Meta(
        id_usuario=id_usuario,
        nombre=nombre.strip(),
        valor_objetivo=valor_objetivo,
        frecuencia=frecuencia,
        valor_cuota=valor_cuota,
        fecha_inicio=fecha_inicio,
    )
    db.session.add(meta)
    db.session.commit()
    return meta


def actualizar_meta(
    meta: Meta,
    nombre: str,
    valor_objetivo: Decimal,
    frecuencia: str,
    valor_cuota: Decimal,
    fecha_inicio: date,
) -> Meta:
    """Actualiza una meta de ahorro."""
    meta.nombre = nombre.strip()
    meta.valor_objetivo = valor_objetivo
    meta.frecuencia = frecuencia
    meta.valor_cuota = valor_cuota
    meta.fecha_inicio = fecha_inicio
    db.session.commit()
    return meta


def eliminar_meta(meta: Meta) -> None:
    """Elimina una meta y sus aportes asociados."""
    db.session.delete(meta)
    db.session.commit()


def registrar_aporte(
    meta: Meta,
    valor: Decimal,
    fecha: date,
    descripcion: str | None = None,
    descontar_saldo: bool = False,
) -> Aporte:
    """Registra un aporte a una meta y opcionalmente lo descuenta como gasto de ahorro."""
    estado = calcular_estado_meta(meta)
    if estado["completada"]:
        raise MetaCompletadaError("Esta meta ya está completada.")

    desc_limpia = (descripcion or "").strip() or None
    id_gasto = None
    if descontar_saldo:
        cat_ahorro = obtener_o_crear_categoria_ahorro(meta.id_usuario)
        desc_gasto = f"Aporte a meta: {meta.nombre}"
        if desc_limpia:
            desc_gasto = f"{desc_gasto} · {desc_limpia}"
        gasto = Gasto(
            id_usuario=meta.id_usuario,
            id_categoria=cat_ahorro.id_categoria,
            valor=valor,
            fecha=fecha,
            descripcion=desc_gasto[:255],
        )
        db.session.add(gasto)
        db.session.flush()
        id_gasto = gasto.id_gasto

    aporte = Aporte(
        id_meta=meta.id_meta,
        id_gasto=id_gasto,
        valor=valor,
        fecha=fecha,
        descripcion=desc_limpia,
    )
    db.session.add(aporte)
    db.session.commit()
    return aporte


def eliminar_aporte_usuario(
    id_usuario: int, id_meta: int, id_aporte: int
) -> None:
    """Elimina un aporte (y su gasto vinculado si existiera) verificando pertenencia."""
    meta = obtener_meta_usuario(id_usuario, id_meta)
    aporte = db.session.scalar(
        db.select(Aporte).filter_by(id_meta=meta.id_meta, id_aporte=id_aporte)
    )
    if aporte is None:
        abort(404)
    if aporte.id_gasto is not None:
        gasto = db.session.get(Gasto, aporte.id_gasto)
        if gasto is not None and gasto.id_usuario == id_usuario:
            db.session.delete(gasto)
    db.session.delete(aporte)
    db.session.commit()


def obtener_recordatorios_usuario(
    id_usuario: int, hoy: date | None = None
) -> dict:
    """Devuelve resumen de metas con cuotas atrasadas para alertas y API."""
    estados = listar_metas_usuario(id_usuario, hoy=hoy)
    atrasadas = [
        {
            "id_meta": e["meta"].id_meta,
            "nombre": e["meta"].nombre,
            "frecuencia": e["meta"].frecuencia,
            "monto_atrasado": float(e["monto_atrasado"]),
            "faltante": float(e["faltante"]),
        }
        for e in estados
        if e["atrasada"]
    ]
    return {
        "total_atrasadas": len(atrasadas),
        "recordatorios": atrasadas,
    }
