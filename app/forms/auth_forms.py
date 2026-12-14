"""Formularios de autenticación (RF01 registro y RF02 inicio de sesión)."""
from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    EqualTo,
    Length,
    ValidationError,
)

from app.constants import MAX_LONGITUD_CONTRASENA, MIN_LONGITUD_CONTRASENA
from app.extensions import db
from app.forms.validators import EMAIL_VALIDATOR, limpiar_texto, normalizar_correo
from app.models import Usuario


class RegistroForm(FlaskForm):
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
    correo = EmailField(
        "Correo electrónico",
        filters=[normalizar_correo],
        validators=[
            DataRequired(message="Escribe tu correo."),
            EMAIL_VALIDATOR,
            Length(max=120, message="Usa máximo 120 caracteres."),
        ],
    )
    contrasena = PasswordField(
        "Contraseña",
        validators=[
            DataRequired(message="Crea una contraseña."),
            Length(
                min=MIN_LONGITUD_CONTRASENA,
                max=MAX_LONGITUD_CONTRASENA,
                message=f"Usa entre {MIN_LONGITUD_CONTRASENA} y {MAX_LONGITUD_CONTRASENA} caracteres.",
            ),
        ],
    )
    confirmar_contrasena = PasswordField(
        "Confirmar contraseña",
        validators=[
            DataRequired(message="Repite la contraseña."),
            EqualTo("contrasena", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Crear cuenta")

    def validate_correo(self, field):
        existente = db.session.scalar(
            db.select(Usuario.id_usuario).filter_by(correo=field.data)
        )
        if existente is not None:
            raise ValidationError("Ese correo ya tiene una cuenta. Inicia sesión.")

    def validate_contrasena(self, field):
        texto = field.data or ""
        if not (any(c.isalpha() for c in texto) and any(c.isdigit() for c in texto)):
            raise ValidationError("Incluye al menos una letra y un número.")


class LoginForm(FlaskForm):
    correo = EmailField(
        "Correo electrónico",
        filters=[normalizar_correo],
        validators=[
            DataRequired(message="Escribe tu correo."),
            EMAIL_VALIDATOR,
        ],
    )
    contrasena = PasswordField(
        "Contraseña",
        validators=[DataRequired(message="Escribe tu contraseña.")],
    )
    recordarme = BooleanField("Mantener la sesión iniciada en este equipo")
    submit = SubmitField("Iniciar sesión")
