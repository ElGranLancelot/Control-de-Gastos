"""Formularios de movimientos recurrentes."""
from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Length

from app.constants import (
    ETIQUETAS_FRECUENCIA_RECURRENTE,
    ETIQUETAS_TIPO_CATEGORIA,
    MAX_VALOR_MONETARIO,
)
from app.forms.validators import limpiar_texto, validar_rango_monetario


class RecurrenteForm(FlaskForm):
    tipo = SelectField(
        "Tipo de movimiento",
        choices=[("gasto", "Gasto"), ("ingreso", "Ingreso")],
        default="gasto",
        validators=[DataRequired(message="Elige el tipo.")],
    )
    id_categoria = SelectField("Categoría", coerce=int)
    valor = DecimalField(
        "Valor (COP)",
        places=2,
        validators=[
            InputRequired(message="Escribe el valor del movimiento."),
            validar_rango_monetario(),
        ],
        render_kw={
            "min": "0.01",
            "max": str(MAX_VALOR_MONETARIO),
            "step": "0.01",
            "placeholder": "0.00",
        },
    )
    frecuencia = SelectField(
        "Frecuencia",
        choices=list(ETIQUETAS_FRECUENCIA_RECURRENTE.items()),
        default="mensual",
        validators=[DataRequired(message="Elige la frecuencia.")],
    )
    proxima_fecha = DateField(
        "Próxima fecha",
        default=date.today,
        validators=[DataRequired(message="Elige una fecha válida.")],
    )
    descripcion = StringField(
        "Descripción",
        filters=[limpiar_texto],
        validators=[
            DataRequired(message="Escribe una descripción (ej. Arriendo o Salario)."),
            Length(max=255, message="Usa máximo 255 caracteres."),
        ],
    )
    submit = SubmitField("Guardar recurrente")


def construir_recurrente_form(categorias: list) -> RecurrenteForm:
    form = RecurrenteForm()
    form.id_categoria.choices = [(0, "Sin categoría (solo ingresos)")] + [
        (
            c.id_categoria,
            f"{c.nombre} ({ETIQUETAS_TIPO_CATEGORIA.get(c.tipo, c.tipo)})",
        )
        for c in categorias
    ]
    return form
