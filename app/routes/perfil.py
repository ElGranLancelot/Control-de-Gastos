"""Rutas de perfil de usuario, cambio de contraseña y respaldo JSON."""
from datetime import date
import json

from flask import Blueprint, Response, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.forms.perfil_forms import CambiarContrasenaForm, PerfilForm
from app.services.auth_service import (
    ContrasenaIncorrectaError,
    actualizar_perfil_usuario,
    cambiar_contrasena_usuario,
    exportar_respaldo_usuario,
)

perfil_bp = Blueprint("perfil", __name__)


@perfil_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Muestra el perfil y actualiza nombre/apellido."""
    perfil_form = PerfilForm(obj=current_user)
    clave_form = CambiarContrasenaForm()

    if perfil_form.validate_on_submit():
        actualizar_perfil_usuario(
            current_user,
            nombre=perfil_form.nombre.data,
            apellido=perfil_form.apellido.data,
        )
        flash("Datos de perfil actualizados.", "success")
        return redirect(url_for("perfil.index"))

    return render_template(
        "perfil/index.html",
        perfil_form=perfil_form,
        clave_form=clave_form,
    )


@perfil_bp.post("/contrasena")
@login_required
def cambiar_contrasena():
    """Actualiza la contraseña del usuario verificando la actual."""
    perfil_form = PerfilForm(obj=current_user)
    clave_form = CambiarContrasenaForm()

    if clave_form.validate_on_submit():
        try:
            cambiar_contrasena_usuario(
                current_user,
                contrasena_actual=clave_form.contrasena_actual.data,
                nueva_contrasena=clave_form.nueva_contrasena.data,
            )
        except ContrasenaIncorrectaError as exc:
            clave_form.contrasena_actual.errors = list(
                clave_form.contrasena_actual.errors
            ) + [str(exc)]
        else:
            flash("Contraseña actualizada.", "success")
            return redirect(url_for("perfil.index"))

    return render_template(
        "perfil/index.html",
        perfil_form=perfil_form,
        clave_form=clave_form,
    )


@perfil_bp.get("/respaldo.json")
@login_required
def respaldo():
    """Descarga un respaldo JSON con todos los datos del usuario."""
    datos = exportar_respaldo_usuario(current_user)
    contenido = json.dumps(datos, ensure_ascii=False, indent=2)
    nombre_archivo = f"respaldo_control_gastos_{date.today().isoformat()}.json"
    return Response(
        contenido,
        mimetype="application/json; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_archivo}"'
        },
    )
