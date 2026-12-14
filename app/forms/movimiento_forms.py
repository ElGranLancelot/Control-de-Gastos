"""Formularios de ingresos y gastos."""
from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Length, NumberRange

from app.constants import MAX_VALOR_MONETARIO
from app.forms.validators import limpiar_texto, validar_rango_monetario


class MovimientoForm(FlaskForm):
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
    fecha = DateField(
        "Fecha",
        default=date.today,
        validators=[DataRequired(message="Elige una fecha válida.")],
    )
    id_categoria = SelectField("Categoría", coerce=int)
    descripcion = StringField(
        "Descripción (opcional)",
        filters=[limpiar_texto],
        validators=[Length(max=255, message="Usa máximo 255 caracteres.")],
    )
    submit = SubmitField("Guardar movimiento")


def construir_movimiento_form(
    tipo: str, categorias: list, obj=None
) -> MovimientoForm:
    """Construye MovimientoForm con opciones y validación según el tipo."""
    form = MovimientoForm(obj=obj)
    opciones = [(c.id_categoria, c.nombre) for c in categorias]
    if tipo == "gasto":
        form.id_categoria.choices = [(0, "Selecciona una categoría")] + opciones
        form.id_categoria.validators = [
            NumberRange(min=1, message="Elige una categoría.")
        ]
    else:
        form.id_categoria.choices = [(0, "Sin categoría")] + opciones
        form.id_categoria.validators = []

    if obj is not None and not form.is_submitted():
        form.id_categoria.data = obj.id_categoria or 0
    return form
