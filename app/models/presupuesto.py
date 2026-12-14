"""Modelo PRESUPUESTO (tope mensual por categoría de gasto)."""
from app.extensions import db


class Presupuesto(db.Model):
    __tablename__ = "presupuesto"
    __table_args__ = (
        db.UniqueConstraint(
            "id_usuario", "id_categoria", name="uq_presupuesto_usuario_categoria"
        ),
        db.CheckConstraint("limite_mensual > 0", name="chk_presupuesto_limite"),
    )

    id_presupuesto = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    id_categoria = db.Column(
        db.Integer,
        db.ForeignKey("categoria.id_categoria", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    limite_mensual = db.Column(db.Numeric(12, 2), nullable=False)

    usuario = db.relationship("Usuario", back_populates="presupuestos")
    categoria = db.relationship("Categoria")

    def __repr__(self) -> str:
        return f"<Presupuesto {self.id_presupuesto} cat={self.id_categoria} {self.limite_mensual}>"
