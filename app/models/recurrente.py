"""Modelo RECURRENTE (plantillas de ingresos o gastos periódicos)."""
from datetime import date

from app.constants import FRECUENCIAS_RECURRENTE
from app.extensions import db


class Recurrente(db.Model):
    __tablename__ = "recurrente"
    __table_args__ = (
        db.CheckConstraint("valor > 0", name="chk_recurrente_valor"),
        db.Index("idx_recurrente_usuario_fecha", "id_usuario", "proxima_fecha"),
    )

    id_recurrente = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    tipo = db.Column(
        db.Enum("ingreso", "gasto", name="tipo_recurrente"), nullable=False
    )
    id_categoria = db.Column(
        db.Integer,
        db.ForeignKey("categoria.id_categoria", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
        index=True,
    )
    valor = db.Column(db.Numeric(12, 2), nullable=False)
    frecuencia = db.Column(
        db.Enum(*FRECUENCIAS_RECURRENTE, name="frecuencia_recurrente"),
        nullable=False,
    )
    proxima_fecha = db.Column(db.Date, nullable=False, default=date.today)
    descripcion = db.Column(db.String(255), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True, server_default="1")

    usuario = db.relationship("Usuario", back_populates="recurrentes")
    categoria = db.relationship("Categoria")

    def __repr__(self) -> str:
        return f"<Recurrente {self.id_recurrente} {self.tipo} {self.valor}>"
