"""Rutas CRUD de metas de ahorro y aportes."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.forms.meta_forms import AporteForm, MetaForm
from app.services.metas_service import (
    MetaCompletadaError,
    actualizar_meta,
    calcular_estado_meta,
    crear_meta,
    eliminar_aporte_usuario,
    eliminar_meta,
    listar_metas_usuario,
    obtener_meta_usuario,
    registrar_aporte,
)

metas_bp = Blueprint("metas", __name__)


@metas_bp.get("/")
@login_required
def index():
    """Lista las metas de ahorro del usuario."""
    metas = listar_metas_usuario(current_user.id_usuario)
    return render_template("metas/index.html", metas=metas)


@metas_bp.route("/nueva", methods=["GET", "POST"])
@login_required
def nueva():
    """Crea una nueva meta de ahorro."""
    form = MetaForm()
    if form.validate_on_submit():
        meta = crear_meta(
            id_usuario=current_user.id_usuario,
            nombre=form.nombre.data,
            valor_objetivo=form.valor_objetivo.data,
            frecuencia=form.frecuencia.data,
            valor_cuota=form.valor_cuota.data,
            fecha_inicio=form.fecha_inicio.data,
        )
        flash("Meta de ahorro creada.", "success")
        return redirect(url_for("metas.detalle", id_meta=meta.id_meta))

    return render_template(
        "metas/form.html",
        form=form,
        titulo_pagina="Nueva meta de ahorro",
        subtitulo="Define tu objetivo y calcula cuántas cuotas necesitas.",
    )


@metas_bp.route("/<int:id_meta>", methods=["GET", "POST"])
@login_required
def detalle(id_meta: int):
    """Muestra el detalle de la meta y permite registrar aportes."""
    meta = obtener_meta_usuario(current_user.id_usuario, id_meta)
    estado = calcular_estado_meta(meta)
    form = AporteForm()

    if form.validate_on_submit():
        try:
            registrar_aporte(
                meta=meta,
                valor=form.valor.data,
                fecha=form.fecha.data,
                descripcion=form.descripcion.data,
                descontar_saldo=form.descontar_saldo.data,
            )
        except MetaCompletadaError as exc:
            flash(str(exc), "info")
        else:
            flash("Aporte registrado.", "success")
        return redirect(url_for("metas.detalle", id_meta=id_meta))

    return render_template("metas/detalle.html", estado=estado, form=form)


@metas_bp.route("/<int:id_meta>/editar", methods=["GET", "POST"])
@login_required
def editar(id_meta: int):
    """Edita una meta de ahorro."""
    meta = obtener_meta_usuario(current_user.id_usuario, id_meta)
    form = MetaForm(obj=meta)
    if form.validate_on_submit():
        actualizar_meta(
            meta=meta,
            nombre=form.nombre.data,
            valor_objetivo=form.valor_objetivo.data,
            frecuencia=form.frecuencia.data,
            valor_cuota=form.valor_cuota.data,
            fecha_inicio=form.fecha_inicio.data,
        )
        flash("Meta actualizada.", "success")
        return redirect(url_for("metas.detalle", id_meta=id_meta))

    return render_template(
        "metas/form.html",
        form=form,
        titulo_pagina="Editar meta",
        subtitulo=f"Ajusta los datos de «{meta.nombre}».",
    )


@metas_bp.post("/<int:id_meta>/eliminar")
@login_required
def eliminar(id_meta: int):
    """Elimina una meta de ahorro y sus aportes."""
    meta = obtener_meta_usuario(current_user.id_usuario, id_meta)
    eliminar_meta(meta)
    flash("Meta eliminada.", "success")
    return redirect(url_for("metas.index"))


@metas_bp.post("/<int:id_meta>/aportes/<int:id_aporte>/eliminar")
@login_required
def eliminar_aporte(id_meta: int, id_aporte: int):
    """Elimina un aporte de una meta."""
    eliminar_aporte_usuario(current_user.id_usuario, id_meta, id_aporte)
    flash("Aporte eliminado.", "success")
    return redirect(url_for("metas.detalle", id_meta=id_meta))
