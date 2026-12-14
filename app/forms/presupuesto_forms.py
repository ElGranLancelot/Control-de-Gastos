"""Formularios de presupuestos mensuales."""
from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, SubmitField
from wtforms.validators import InputRequired, NumberRange

from app.constants import MAX_VALOR_MONETARIO
from app.forms.validators import validar_rango_monetario


class PresupuestoForm(FlaskForm):
    id_categoria = SelectField(
        "Categoría de gasto",
        coerce=int,
        validators=[NumberRange(min=1, message="Elige una categoría.")],
    )
    limite_mensual = DecimalField(
        "Tope mensual (COP)",
        places=2,
        validators=[
            InputRequired(message="Escribe el tope mensual."),
            validar_rango_monetario(),
        ],
        render_kw={
            "min": "0.01",
            "max": str(MAX_VALOR_MONETARIO),
            "step": "0.01",
            "placeholder": "0.00",
        },
    )
    submit = SubmitField("Guardar presupuesto")


def construir_presupuesto_form(categorias_gasto: list) -> PresupuestoForm:
    form = PresupuestoForm()
    form.id_categoria.choices = [(0, "Selecciona una categoría")] + [
        (c.id_categoria, c.nombre) for c in categorias_gasto
    ]
    return form
