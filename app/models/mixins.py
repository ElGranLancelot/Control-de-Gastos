"""Mixins reutilizables para modelos SQLAlchemy."""
from datetime import date

from sqlalchemy.orm import declared_attr

from app.extensions import db


class MovimientoBaseMixin:
    """Columnas comunes entre movimientos financieros (Ingreso y Gasto)."""

    @declared_attr
    def id_usuario(cls):
        return db.Column(
            db.Integer,
            db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
            nullable=False,
        )

    @declared_attr
    def valor(cls):
        return db.Column(db.Numeric(12, 2), nullable=False)

    @declared_attr
    def fecha(cls):
        return db.Column(db.Date, nullable=False, default=date.today)

    @declared_attr
    def descripcion(cls):
        return db.Column(db.String(255), nullable=True)
