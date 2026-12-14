"""Filtros y validadores reutilizables para formularios WTForms."""
from wtforms.validators import Email, ValidationError

from app.constants import MAX_VALOR_MONETARIO, MIN_VALOR_MONETARIO

EMAIL_VALIDATOR = Email(
    message="Escribe un correo válido, por ejemplo nombre@correo.com."
)


def limpiar_texto(valor):
    """Elimina espacios al inicio y al final si el valor es texto."""
    return valor.strip() if isinstance(valor, str) else valor


def normalizar_correo(valor):
    """Normaliza correos a minúsculas sin espacios laterales."""
    return valor.strip().lower() if isinstance(valor, str) else valor


def validar_rango_monetario(
    mensaje_min: str = "El valor debe ser mayor a cero.",
    mensaje_max: str = "El valor supera el límite máximo permitido (9.999.999.999,99).",
):
    """Validador WTForms que diferencia montos <= 0 de montos que superan el máximo."""

    def _validador(_form, field):
        if field.data is None:
            return
        if field.data < MIN_VALOR_MONETARIO:
            raise ValidationError(mensaje_min)
        if field.data > MAX_VALOR_MONETARIO:
            raise ValidationError(mensaje_max)

    return _validador
