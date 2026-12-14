"""Rutas CRUD y ejecución de movimientos recurrentes."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.forms.recurrente_forms import construir_recurrente_form
from app.services.categorias_service import listar_categorias_usuario
from app.services.recurrentes_service import (
    aplicar_recurrente,
    crear_recurrente,
    eliminar_recurrente,
    listar_recurrentes_usuario,
    obtener_recurrente_usuario,
)

recurrentes_bp = Blueprint("recurrentes", __name__)


@recurrentes_bp.get("/")
@login_required
def index():
    """Lista las plantillas de movimientos recurrentes."""
    recurrentes = listar_recurrentes_usuario(current_user.id_usuario)
    return render_template("recurrentes/index.html", recurrentes=recurrentes)


@recurrentes_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    """Crea una nueva plantilla de movimiento recurrente."""
    categorias = listar_categorias_usuario(current_user.id_usuario)
    form = construir_recurrente_form(categorias)

    if form.validate_on_submit():
        try:
            crear_recurrente(
                id_usuario=current_user.id_usuario,
                tipo=form.tipo.data,
                valor=form.valor.data,
                frecuencia=form.frecuencia.data,
                proxima_fecha=form.proxima_fecha.data,
                descripcion=form.descripcion.data,
                id_categoria=form.id_categoria.data or None,
            )
        except ValueError as exc:
            form.id_categoria.errors = list(form.id_categoria.errors) + [str(exc)]
        else:
            flash("Movimiento recurrente creado.", "success")
            return redirect(url_for("recurrentes.index"))

    return render_template("recurrentes/form.html", form=form)


@recurrentes_bp.post("/<int:id_recurrente>/aplicar")
@login_required
def aplicar(id_recurrente: int):
    """Registra el movimiento recurrente con fecha de hoy y avanza la próxima fecha."""
    rec = obtener_recurrente_usuario(current_user.id_usuario, id_recurrente)
    try:
        aplicar_recurrente(rec)
    except ValueError as exc:
        flash(str(exc), "danger")
    else:
        flash(
            f"Movimiento «{rec.descripcion}» registrado. Próxima fecha: {rec.proxima_fecha.strftime('%d/%m/%Y')}.",
            "success",
        )
    return redirect(url_for("recurrentes.index"))


@recurrentes_bp.post("/<int:id_recurrente>/eliminar")
@login_required
def eliminar(id_recurrente: int):
    """Elimina una plantilla de movimiento recurrente."""
    rec = obtener_recurrente_usuario(current_user.id_usuario, id_recurrente)
    eliminar_recurrente(rec)
    flash("Plantilla recurrente eliminada.", "success")
    return redirect(url_for("recurrentes.index"))
