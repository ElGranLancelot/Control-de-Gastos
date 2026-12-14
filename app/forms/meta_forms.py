"""Formularios de metas de ahorro y aportes."""
from datetime import date

from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Length, ValidationError

from app.constants import ETIQUETAS_FRECUENCIA_META, MAX_VALOR_MONETARIO
from app.forms.validators import limpiar_texto, validar_rango_monetario


class MetaForm(FlaskForm):
    nombre = StringField(
        "¿Qué quieres lograr?",
        filters=[limpiar_texto],
        validators=[
            DataRequired(message="Escribe un nombre para tu meta."),
            Length(max=100, message="Usa máximo 100 caracteres."),
        ],
    )
    valor_objetivo = DecimalField(
        "¿Cuánto cuesta? (COP)",
        places=2,
        validators=[
            InputRequired(message="Escribe el valor de la meta."),
            validar_rango_monetario(mensaje_min="Escribe un valor mayor a cero."),
        ],
        render_kw={
            "min": "0.01",
            "max": str(MAX_VALOR_MONETARIO),
            "step": "0.01",
            "placeholder": "0.00",
        },
    )
    frecuencia = SelectField(
        "¿Cada cuánto vas a ahorrar?",
        choices=list(ETIQUETAS_FRECUENCIA_META.items()),
        validators=[DataRequired(message="Elige una frecuencia.")],
    )
    valor_cuota = DecimalField(
        "¿Cuánto vas a guardar cada vez? (COP)",
        places=2,
        validators=[
            InputRequired(message="Escribe el valor de la cuota."),
            validar_rango_monetario(mensaje_min="Escribe un valor mayor a cero."),
        ],
        render_kw={
            "min": "0.01",
            "max": str(MAX_VALOR_MONETARIO),
            "step": "0.01",
            "placeholder": "0.00",
        },
    )
    fecha_inicio = DateField(
        "¿Cuándo empiezas?",
        default=date.today,
        validators=[DataRequired(message="Elige la fecha de inicio.")],
    )
    submit = SubmitField("Guardar meta")

    def validate_valor_cuota(self, field):
        if (
            self.valor_objetivo.data is not None
            and field.data is not None
            and field.data > self.valor_objetivo.data
        ):
            raise ValidationError(
                "La cuota no puede ser mayor que el valor de la meta."
            )


class AporteForm(FlaskForm):
    valor = DecimalField(
        "Valor del aporte (COP)",
        places=2,
        validators=[
            InputRequired(message="Escribe el valor del aporte."),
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
    descripcion = StringField(
        "Descripción (opcional)",
        filters=[limpiar_texto],
        validators=[Length(max=255, message="Usa máximo 255 caracteres.")],
    )
    descontar_saldo = BooleanField(
        "Registrar también como movimiento de ahorro (descuenta del saldo disponible)"
    )
    submit = SubmitField("Guardar aporte")
