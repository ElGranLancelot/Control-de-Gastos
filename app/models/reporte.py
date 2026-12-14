"""Modelo REPORTE (registro de reportes generados por el usuario)."""
from app.constants import TIPOS_REPORTE
from app.extensions import db


class Reporte(db.Model):
    __tablename__ = "reporte"

    id_reporte = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
        index=True,
    )
    fecha = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    tipo = db.Column(db.Enum(*TIPOS_REPORTE, name="tipo_reporte"), nullable=False)

    usuario = db.relationship("Usuario", back_populates="reportes")

    def __repr__(self) -> str:
        return f"<Reporte {self.id_reporte} {self.tipo}>"
