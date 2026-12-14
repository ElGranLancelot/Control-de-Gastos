"""Servicios de negocio para categorías de usuario."""
from flask import abort
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.constants import CATEGORIAS_PREDETERMINADAS, TIPOS_CATEGORIA
from app.extensions import db
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.ingreso import Ingreso


class CategoriaDuplicadaError(Exception):
    """Se lanza cuando el usuario ya tiene una categoría con ese nombre."""


class CategoriaEnUsoError(Exception):
    """Se lanza al intentar borrar una categoría que tiene gastos asociados."""


def crear_predeterminadas(usuario) -> list[Categoria]:
    """Agrega las categorías base a un usuario nuevo (sin hacer commit)."""
    categorias = [
        Categoria(usuario=usuario, nombre=nombre, descripcion=descripcion, tipo=tipo)
        for nombre, descripcion, tipo in CATEGORIAS_PREDETERMINADAS
    ]
    db.session.add_all(categorias)
    return categorias


def categoria_tiene_gastos(id_categoria: int) -> bool:
    """Devuelve True si la categoría tiene al menos un gasto asociado."""
    existente = db.session.scalar(
        db.select(Gasto.id_gasto).filter_by(id_categoria=id_categoria).limit(1)
    )
    return existente is not None


def listar_categorias_usuario(
    id_usuario: int, tipo: str | None = None
) -> list[Categoria]:
    """Lista las categorías de un usuario, opcionalmente filtradas por tipo."""
    consulta = db.select(Categoria).filter(Categoria.id_usuario == id_usuario)
    if tipo in ("gasto", "ingreso"):
        consulta = consulta.filter(Categoria.tipo.in_([tipo, "ambos"]))
    return list(db.session.scalars(consulta.order_by(Categoria.nombre.asc())))


def listar_categorias_con_conteos(id_usuario: int) -> list[dict]:
    """Lista categorías con el conteo de gastos e ingresos vinculados."""
    gastos_subq = (
        db.select(
            Gasto.id_categoria,
            func.count(Gasto.id_gasto).label("num_gastos"),
        )
        .filter(Gasto.id_usuario == id_usuario)
        .group_by(Gasto.id_categoria)
        .subquery()
    )
    ingresos_subq = (
        db.select(
            Ingreso.id_categoria,
            func.count(Ingreso.id_ingreso).label("num_ingresos"),
        )
        .filter(Ingreso.id_usuario == id_usuario)
        .group_by(Ingreso.id_categoria)
        .subquery()
    )
    filas = db.session.execute(
        db.select(
            Categoria,
            func.coalesce(gastos_subq.c.num_gastos, 0),
            func.coalesce(ingresos_subq.c.num_ingresos, 0),
        )
        .outerjoin(
            gastos_subq, Categoria.id_categoria == gastos_subq.c.id_categoria
        )
        .outerjoin(
            ingresos_subq, Categoria.id_categoria == ingresos_subq.c.id_categoria
        )
        .filter(Categoria.id_usuario == id_usuario)
        .order_by(Categoria.nombre.asc())
    ).all()

    return [
        {
            "categoria": cat,
            "num_gastos": int(num_gastos),
            "num_ingresos": int(num_ingresos),
        }
        for cat, num_gastos, num_ingresos in filas
    ]


def obtener_categoria_usuario(id_usuario: int, id_categoria: int) -> Categoria:
    """Obtiene una categoría del usuario o responde 404 si no existe o es ajena."""
    categoria = db.session.scalar(
        db.select(Categoria).filter_by(
            id_usuario=id_usuario, id_categoria=id_categoria
        )
    )
    if categoria is None:
        abort(404)
    return categoria


def _existe_nombre_duplicado(
    id_usuario: int, nombre: str, excluir_id: int | None = None
) -> bool:
    consulta = db.select(Categoria.id_categoria).filter(
        Categoria.id_usuario == id_usuario,
        func.lower(Categoria.nombre) == nombre.strip().lower(),
    )
    if excluir_id is not None:
        consulta = consulta.filter(Categoria.id_categoria != excluir_id)
    return db.session.scalar(consulta.limit(1)) is not None


def crear_categoria(
    id_usuario: int,
    nombre: str,
    descripcion: str | None = None,
    tipo: str = "gasto",
) -> Categoria:
    """Crea una categoría para el usuario validando unicidad y tipo."""
    nombre_limpio = nombre.strip()
    tipo_final = tipo if tipo in TIPOS_CATEGORIA else "gasto"
    if _existe_nombre_duplicado(id_usuario, nombre_limpio):
        raise CategoriaDuplicadaError("Ya tienes una categoría con ese nombre.")

    categoria = Categoria(
        id_usuario=id_usuario,
        nombre=nombre_limpio,
        descripcion=(descripcion or "").strip() or None,
        tipo=tipo_final,
    )
    db.session.add(categoria)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CategoriaDuplicadaError(
            "Ya tienes una categoría con ese nombre."
        ) from exc
    return categoria


def actualizar_categoria(
    categoria: Categoria,
    nombre: str,
    descripcion: str | None = None,
    tipo: str = "gasto",
) -> Categoria:
    """Actualiza nombre, descripción y tipo de una categoría validando duplicados."""
    nombre_limpio = nombre.strip()
    if _existe_nombre_duplicado(
        categoria.id_usuario, nombre_limpio, excluir_id=categoria.id_categoria
    ):
        raise CategoriaDuplicadaError("Ya tienes una categoría con ese nombre.")

    categoria.nombre = nombre_limpio
    categoria.descripcion = (descripcion or "").strip() or None
    if tipo in TIPOS_CATEGORIA:
        categoria.tipo = tipo
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CategoriaDuplicadaError(
            "Ya tienes una categoría con ese nombre."
        ) from exc
    return categoria


def obtener_o_crear_categoria_ahorro(id_usuario: int) -> Categoria:
    """Obtiene o crea la categoría de gasto 'Ahorro en metas' para el usuario."""
    existente = db.session.scalar(
        db.select(Categoria).filter(
            Categoria.id_usuario == id_usuario,
            func.lower(Categoria.nombre) == "ahorro en metas",
        )
    )
    if existente is not None:
        if existente.tipo == "ingreso":
            existente.tipo = "ambos"
            db.session.flush()
        return existente

    categoria = Categoria(
        id_usuario=id_usuario,
        nombre="Ahorro en metas",
        descripcion="Aportes transferidos desde metas de ahorro",
        tipo="gasto",
    )
    db.session.add(categoria)
    db.session.flush()
    return categoria


def eliminar_categoria(categoria: Categoria) -> None:
    """Elimina la categoría si no tiene gastos asociados."""
    if categoria_tiene_gastos(categoria.id_categoria):
        raise CategoriaEnUsoError(
            "No puedes eliminar esta categoría porque tiene gastos registrados."
        )

    db.session.delete(categoria)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CategoriaEnUsoError(
            "No puedes eliminar esta categoría porque tiene gastos registrados."
        ) from exc
