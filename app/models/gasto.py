"""Modelo GASTO (la categoría es obligatoria)."""
from app.extensions import db
from app.models.mixins import MovimientoBaseMixin


class Gasto(MovimientoBaseMixin, db.Model):
    __tablename__ = "gasto"
    __table_args__ = (
        db.CheckConstraint("valor > 0", name="chk_gasto_valor"),
        db.Index("idx_gasto_usuario_fecha", "id_usuario", "fecha"),
    )

    TIPO = "gasto"  # útil para el historial unificado (RF08)

    id_gasto = db.Column(db.Integer, primary_key=True)
    id_categoria = db.Column(
        db.Integer,
        db.ForeignKey(
            "categoria.id_categoria", ondelete="RESTRICT", onupdate="CASCADE"
        ),
        nullable=False,
        index=True,
    )

    usuario = db.relationship("Usuario", back_populates="gastos")
    categoria = db.relationship("Categoria", back_populates="gastos")

    def __repr__(self) -> str:
        return f"<Gasto {self.id_gasto} {self.valor} {self.fecha}>"
