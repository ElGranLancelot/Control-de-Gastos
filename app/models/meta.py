"""Modelos META y APORTE para metas de ahorro."""
from datetime import date

from app.constants import FRECUENCIAS_META
from app.extensions import db


class Meta(db.Model):
    __tablename__ = "meta"
    __table_args__ = (
        db.CheckConstraint("valor_objetivo > 0", name="chk_meta_objetivo"),
        db.CheckConstraint("valor_cuota > 0", name="chk_meta_cuota"),
        db.Index("idx_meta_usuario", "id_usuario"),
    )

    id_meta = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    nombre = db.Column(db.String(100), nullable=False)
    valor_objetivo = db.Column(db.Numeric(14, 2), nullable=False)
    frecuencia = db.Column(
        db.Enum(*FRECUENCIAS_META, name="frecuencia_meta"), nullable=False
    )
    valor_cuota = db.Column(db.Numeric(12, 2), nullable=False)
    fecha_inicio = db.Column(db.Date, nullable=False, default=date.today)
    fecha_creacion = db.Column(
        db.DateTime, nullable=False, server_default=db.func.now()
    )

    usuario = db.relationship("Usuario", back_populates="metas")
    aportes = db.relationship(
        "Aporte",
        back_populates="meta",
        cascade="all, delete-orphan",
        order_by="Aporte.fecha.desc(), Aporte.id_aporte.desc()",
    )

    def __repr__(self) -> str:
        return f"<Meta {self.id_meta} {self.nombre}>"


class Aporte(db.Model):
    __tablename__ = "aporte"
    __table_args__ = (
        db.CheckConstraint("valor > 0", name="chk_aporte_valor"),
        db.Index("idx_aporte_meta", "id_meta"),
    )

    id_aporte = db.Column(db.Integer, primary_key=True)
    id_meta = db.Column(
        db.Integer,
        db.ForeignKey("meta.id_meta", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    id_gasto = db.Column(
        db.Integer,
        db.ForeignKey("gasto.id_gasto", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    valor = db.Column(db.Numeric(12, 2), nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    descripcion = db.Column(db.String(255), nullable=True)
    nota = db.Column(db.String(255), nullable=True)

    meta = db.relationship("Meta", back_populates="aportes")
    gasto = db.relationship("Gasto")

    def __repr__(self) -> str:
        return f"<Aporte {self.id_aporte} {self.valor} {self.fecha}>"
