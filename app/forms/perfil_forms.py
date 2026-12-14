"""Formularios de perfil de usuario y cambio de contraseña."""
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError

from app.constants import MAX_LONGITUD_CONTRASENA, MIN_LONGITUD_CONTRASENA
from app.forms.validators import limpiar_texto


class PerfilForm(FlaskForm):
    nombre = StringField(
        "Nombre",
        filters=[limpiar_texto],
        validators=[
            DataRequired(message="Escribe tu nombre."),
            Length(max=80, message="Usa máximo 80 caracteres."),
        ],
    )
    apellido = StringField(
        "Apellido",
        filters=[limpiar_texto],
        validators=[
            DataRequired(message="Escribe tu apellido."),
            Length(max=80, message="Usa máximo 80 caracteres."),
        ],
    )
    submit = SubmitField("Guardar cambios")


class CambiarContrasenaForm(FlaskForm):
    contrasena_actual = PasswordField(
        "Contraseña actual",
        validators=[DataRequired(message="Escribe tu contraseña actual.")],
    )
    nueva_contrasena = PasswordField(
        "Nueva contraseña",
        validators=[
            DataRequired(message="Escribe la nueva contraseña."),
            Length(
                min=MIN_LONGITUD_CONTRASENA,
                max=MAX_LONGITUD_CONTRASENA,
                message=f"Usa entre {MIN_LONGITUD_CONTRASENA} y {MAX_LONGITUD_CONTRASENA} caracteres.",
            ),
        ],
    )
    confirmar_nueva_contrasena = PasswordField(
        "Confirmar nueva contraseña",
        validators=[
            DataRequired(message="Repite la nueva contraseña."),
            EqualTo("nueva_contrasena", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Actualizar contraseña")

    def validate_nueva_contrasena(self, field):
        texto = field.data or ""
        if not (any(c.isalpha() for c in texto) and any(c.isdigit() for c in texto)):
            raise ValidationError("Incluye al menos una letra y un número.")
