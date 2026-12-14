"""Rutas de presupuestos mensuales por categoría."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.forms.presupuesto_forms import construir_presupuesto_form
from app.services.categorias_service import listar_categorias_usuario
from app.services.presupuestos_service import (
    eliminar_presupuesto_usuario,
    guardar_presupuesto,
    listar_presupuestos_estado,
)

presupuestos_bp = Blueprint("presupuestos", __name__)


@presupuestos_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Muestra y configura los presupuestos mensuales del usuario."""
    categorias_gasto = listar_categorias_usuario(
        current_user.id_usuario, tipo="gasto"
    )
    form = construir_presupuesto_form(categorias_gasto)

    if form.validate_on_submit():
        try:
            guardar_presupuesto(
                id_usuario=current_user.id_usuario,
                id_categoria=form.id_categoria.data,
                limite_mensual=form.limite_mensual.data,
            )
        except ValueError as exc:
            form.id_categoria.errors = list(form.id_categoria.errors) + [str(exc)]
        else:
            flash("Presupuesto mensual guardado.", "success")
            return redirect(url_for("presupuestos.index"))

    presupuestos = listar_presupuestos_estado(current_user.id_usuario)
    return render_template(
        "presupuestos/index.html",
        form=form,
        presupuestos=presupuestos,
    )


@presupuestos_bp.post("/<int:id_presupuesto>/eliminar")
@login_required
def eliminar(id_presupuesto: int):
    """Elimina un presupuesto configurado."""
    eliminar_presupuesto_usuario(current_user.id_usuario, id_presupuesto)
    flash("Presupuesto eliminado.", "success")
    return redirect(url_for("presupuestos.index"))
