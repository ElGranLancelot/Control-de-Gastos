"""Rutas de autenticación: RF01 (registro), RF02 (login) y RF11 (logout)."""
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app.forms.auth_forms import LoginForm, RegistroForm
from app.services.auth_service import (
    CorreoDuplicadoError,
    autenticar_usuario,
    registrar_usuario,
)
from app.utils.seguridad import destino_seguro

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/registro", methods=["GET", "POST"])
def registro():
    """RF01 - Registro de usuario."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegistroForm()
    if form.validate_on_submit():
        try:
            registrar_usuario(
                nombre=form.nombre.data,
                apellido=form.apellido.data,
                correo=form.correo.data,
                contrasena=form.contrasena.data,
            )
        except CorreoDuplicadoError as exc:
            form.correo.errors = list(form.correo.errors) + [str(exc)]
        else:
            flash("Tu cuenta está lista. Inicia sesión para empezar.", "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/registro.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """RF02 - Inicio de sesión."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        usuario = autenticar_usuario(form.correo.data, form.contrasena.data)
        if usuario is not None:
            login_user(usuario, remember=form.recordarme.data)
            session.permanent = True
            destino = destino_seguro(request.args.get("next"))
            return redirect(destino or url_for("dashboard.index"))

        # Mismo mensaje para correo inexistente o clave errada
        flash("El correo o la contraseña no coinciden.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.post("/logout")
@login_required
def logout():
    """RF11 - Cerrar sesión (por POST, protegido con CSRF)."""
    logout_user()
    flash("Cerraste sesión. Hasta pronto.", "info")
    return redirect(url_for("auth.login"))
