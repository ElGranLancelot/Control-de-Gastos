"""Rutas CRUD de categorías (RF07)."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.constants import ETIQUETAS_TIPO_CATEGORIA
from app.forms.categoria_forms import CategoriaForm
from app.services.categorias_service import (
    CategoriaDuplicadaError,
    CategoriaEnUsoError,
    actualizar_categoria,
    crear_categoria,
    eliminar_categoria,
    listar_categorias_con_conteos,
    obtener_categoria_usuario,
)

categorias_bp = Blueprint("categorias", __name__)


@categorias_bp.get("/")
@login_required
def index():
    """Lista las categorías del usuario."""
    categorias = listar_categorias_con_conteos(current_user.id_usuario)
    return render_template(
        "categorias/index.html",
        categorias=categorias,
        etiquetas_tipo=ETIQUETAS_TIPO_CATEGORIA,
    )


@categorias_bp.route("/nueva", methods=["GET", "POST"])
@login_required
def nueva():
    """Crea una nueva categoría."""
    form = CategoriaForm()
    if form.validate_on_submit():
        try:
            crear_categoria(
                id_usuario=current_user.id_usuario,
                nombre=form.nombre.data,
                descripcion=form.descripcion.data,
                tipo=form.tipo.data,
            )
        except CategoriaDuplicadaError as exc:
            form.nombre.errors = list(form.nombre.errors) + [str(exc)]
        else:
            flash("Categoría creada.", "success")
            return redirect(url_for("categorias.index"))

    return render_template(
        "categorias/form.html",
        form=form,
        titulo_pagina="Nueva categoría",
        subtitulo="Organiza tus ingresos y gastos a tu manera.",
    )


@categorias_bp.route("/<int:id_categoria>/editar", methods=["GET", "POST"])
@login_required
def editar(id_categoria: int):
    """Edita una categoría existente."""
    categoria = obtener_categoria_usuario(current_user.id_usuario, id_categoria)
    form = CategoriaForm(obj=categoria)
    if form.validate_on_submit():
        try:
            actualizar_categoria(
                categoria=categoria,
                nombre=form.nombre.data,
                descripcion=form.descripcion.data,
                tipo=form.tipo.data,
            )
        except CategoriaDuplicadaError as exc:
            form.nombre.errors = list(form.nombre.errors) + [str(exc)]
        else:
            flash("Categoría actualizada.", "success")
            return redirect(url_for("categorias.index"))

    return render_template(
        "categorias/form.html",
        form=form,
        titulo_pagina="Editar categoría",
        subtitulo=f"Editando «{categoria.nombre}».",
    )


@categorias_bp.post("/<int:id_categoria>/eliminar")
@login_required
def eliminar(id_categoria: int):
    """Elimina una categoría si no tiene gastos asociados."""
    categoria = obtener_categoria_usuario(current_user.id_usuario, id_categoria)
    try:
        eliminar_categoria(categoria)
    except CategoriaEnUsoError as exc:
        flash(str(exc), "danger")
    else:
        flash("Categoría eliminada.", "success")
    return redirect(url_for("categorias.index"))
