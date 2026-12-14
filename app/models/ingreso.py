"""Modelo INGRESO (la categoría es opcional)."""
from app.extensions import db
from app.models.mixins import MovimientoBaseMixin


class Ingreso(MovimientoBaseMixin, db.Model):
    __tablename__ = "ingreso"
    __table_args__ = (
        db.CheckConstraint("valor > 0", name="chk_ingreso_valor"),
        db.Index("idx_ingreso_usuario_fecha", "id_usuario", "fecha"),
    )

    TIPO = "ingreso"  # útil para el historial unificado (RF08)

    id_ingreso = db.Column(db.Integer, primary_key=True)
    id_categoria = db.Column(
        db.Integer,
        db.ForeignKey(
            "categoria.id_categoria", ondelete="SET NULL", onupdate="CASCADE"
        ),
        nullable=True,
        index=True,
    )

    usuario = db.relationship("Usuario", back_populates="ingresos")
    categoria = db.relationship("Categoria", back_populates="ingresos")

    def __repr__(self) -> str:
        return f"<Ingreso {self.id_ingreso} {self.valor} {self.fecha}>"
