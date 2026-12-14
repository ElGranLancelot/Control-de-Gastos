"""Formularios de gestión de categorías."""
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

from app.constants import ETIQUETAS_TIPO_CATEGORIA
from app.forms.validators import limpiar_texto


class CategoriaForm(FlaskForm):
    nombre = StringField(
        "Nombre de la categoría",
        filters=[limpiar_texto],
        validators=[
            DataRequired(message="Escribe un nombre para la categoría."),
            Length(max=60, message="Usa máximo 60 caracteres."),
        ],
    )
    tipo = SelectField(
        "Aplica para",
        choices=list(ETIQUETAS_TIPO_CATEGORIA.items()),
        default="gasto",
        validators=[DataRequired(message="Elige a qué tipo de movimiento aplica.")],
    )
    descripcion = TextAreaField(
        "Descripción (opcional)",
        filters=[limpiar_texto],
        validators=[Length(max=255, message="Usa máximo 255 caracteres.")],
    )
    submit = SubmitField("Guardar categoría")
