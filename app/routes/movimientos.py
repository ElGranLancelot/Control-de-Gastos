"""Rutas CRUD e historial unificado de movimientos (RF03, RF04, RF08, RF09)."""
from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.forms.movimiento_forms import construir_movimiento_form
from app.services.categorias_service import listar_categorias_usuario
from app.services.movimientos_service import (
    actualizar_movimiento,
    crear_movimiento,
    eliminar_movimiento,
    listar_movimientos_filtrados,
    obtener_modelo_movimiento,
    obtener_movimiento_usuario,
    resumen_saldo_usuario,
)

movimientos_bp = Blueprint("movimientos", __name__)


def _parsear_fecha(valor: str | None) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


def _parsear_entero(valor: str | None) -> int | None:
    if not valor:
        return None
    try:
        numero = int(valor)
        return numero if numero > 0 else None
    except ValueError:
        return None


def _atajos_fecha(hoy: date) -> list[dict[str, str]]:
    inicio_mes = hoy.replace(day=1)
    fin_mes_pasado = inicio_mes - timedelta(days=1)
    inicio_mes_pasado = fin_mes_pasado.replace(day=1)
    hace_30 = hoy - timedelta(days=29)
    return [
        {"etiqueta": "Hoy", "desde": hoy.isoformat(), "hasta": hoy.isoformat()},
        {"etiqueta": "Este mes", "desde": inicio_mes.isoformat(), "hasta": hoy.isoformat()},
        {
            "etiqueta": "Mes pasado",
            "desde": inicio_mes_pasado.isoformat(),
            "hasta": fin_mes_pasado.isoformat(),
        },
        {
            "etiqueta": "Últimos 30 días",
            "desde": hace_30.isoformat(),
            "hasta": hoy.isoformat(),
        },
    ]


@movimientos_bp.get("/")
@login_required
def index():
    """Historial unificado de ingresos y gastos con filtros, búsqueda y paginación."""
    tipo = request.args.get("tipo", "todos")
    if tipo not in ("todos", "ingreso", "gasto"):
        tipo = "todos"
    id_categoria = _parsear_entero(request.args.get("categoria"))
    desde = _parsear_fecha(request.args.get("desde"))
    hasta = _parsear_fecha(request.args.get("hasta"))
    busqueda = (request.args.get("q") or "").strip()
    pagina = _parsear_entero(request.args.get("pagina")) or 1

    categorias = listar_categorias_usuario(current_user.id_usuario)
    resumen = resumen_saldo_usuario(current_user.id_usuario)
    resultado = listar_movimientos_filtrados(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        id_categoria=id_categoria,
        desde=desde,
        hasta=hasta,
        busqueda=busqueda,
        pagina=pagina,
    )
    hay_filtros = bool(
        tipo != "todos"
        or id_categoria
        or resultado["desde"]
        or resultado["hasta"]
        or busqueda
    )
    return render_template(
        "movimientos/index.html",
        categorias=categorias,
        resumen=resumen,
        movimientos=resultado["movimientos"],
        total_movimientos=resultado["total_movimientos"],
        pagina=resultado["pagina"],
        total_paginas=resultado["total_paginas"],
        total_ingresos_filtrado=resultado["total_ingresos_filtrado"],
        total_gastos_filtrado=resultado["total_gastos_filtrado"],
        atajos_fecha=_atajos_fecha(date.today()),
        filtros={
            "tipo": tipo,
            "categoria": id_categoria or "",
            "desde": resultado["desde"].isoformat() if resultado["desde"] else "",
            "hasta": resultado["hasta"].isoformat() if resultado["hasta"] else "",
            "q": busqueda,
        },
        hay_filtros=hay_filtros,
    )


@movimientos_bp.route("/nuevo/<tipo>", methods=["GET", "POST"])
@login_required
def nuevo(tipo: str):
    """Registra un nuevo ingreso o gasto."""
    obtener_modelo_movimiento(tipo)
    categorias = listar_categorias_usuario(current_user.id_usuario, tipo=tipo)
    form = construir_movimiento_form(tipo, categorias)

    if form.validate_on_submit():
        try:
            crear_movimiento(
                id_usuario=current_user.id_usuario,
                tipo=tipo,
                valor=form.valor.data,
                fecha=form.fecha.data,
                id_categoria=form.id_categoria.data or None,
                descripcion=form.descripcion.data,
            )
        except ValueError as exc:
            form.id_categoria.errors = list(form.id_categoria.errors) + [str(exc)]
        else:
            etiqueta = "Ingreso" if tipo == "ingreso" else "Gasto"
            flash(f"{etiqueta} registrado.", "success")
            return redirect(url_for("movimientos.index"))

    return render_template(
        "movimientos/form.html",
        form=form,
        tipo=tipo,
        titulo_pagina="Nuevo ingreso" if tipo == "ingreso" else "Nuevo gasto",
    )


@movimientos_bp.route("/<tipo>/<int:id_movimiento>/editar", methods=["GET", "POST"])
@login_required
def editar(tipo: str, id_movimiento: int):
    """Edita un ingreso o gasto existente."""
    movimiento = obtener_movimiento_usuario(
        current_user.id_usuario, tipo, id_movimiento
    )
    categorias = listar_categorias_usuario(current_user.id_usuario, tipo=tipo)
    form = construir_movimiento_form(tipo, categorias, obj=movimiento)

    if form.validate_on_submit():
        try:
            actualizar_movimiento(
                movimiento=movimiento,
                valor=form.valor.data,
                fecha=form.fecha.data,
                id_categoria=form.id_categoria.data or None,
                descripcion=form.descripcion.data,
            )
        except ValueError as exc:
            form.id_categoria.errors = list(form.id_categoria.errors) + [str(exc)]
        else:
            etiqueta = "Ingreso" if tipo == "ingreso" else "Gasto"
            flash(f"{etiqueta} actualizado.", "success")
            return redirect(url_for("movimientos.index"))

    return render_template(
        "movimientos/form.html",
        form=form,
        tipo=tipo,
        titulo_pagina="Editar ingreso" if tipo == "ingreso" else "Editar gasto",
    )


@movimientos_bp.post("/<tipo>/<int:id_movimiento>/eliminar")
@login_required
def eliminar(tipo: str, id_movimiento: int):
    """Elimina un ingreso o gasto."""
    movimiento = obtener_movimiento_usuario(
        current_user.id_usuario, tipo, id_movimiento
    )
    eliminar_movimiento(movimiento)
    etiqueta = "Ingreso" if tipo == "ingreso" else "Gasto"
    flash(f"{etiqueta} eliminado.", "success")
    return redirect(url_for("movimientos.index"))
