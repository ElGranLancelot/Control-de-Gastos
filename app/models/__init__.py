"""Importa todos los modelos para que SQLAlchemy y Flask-Migrate los registren."""
from app.models.categoria import Categoria
from app.models.gasto import Gasto
from app.models.ingreso import Ingreso
from app.models.meta import Aporte, Meta
from app.models.presupuesto import Presupuesto
from app.models.recurrente import Recurrente
from app.models.reporte import Reporte
from app.models.usuario import Usuario

__all__ = [
    "Usuario",
    "Categoria",
    "Ingreso",
    "Gasto",
    "Reporte",
    "Meta",
    "Aporte",
    "Presupuesto",
    "Recurrente",
]
