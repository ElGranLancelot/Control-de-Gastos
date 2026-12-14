"""Modelo CATEGORIA (cada categoría pertenece a un usuario)."""
from app.constants import CATEGORIAS_PREDETERMINADAS, TIPOS_CATEGORIA
from app.extensions import db


class Categoria(db.Model):
    __tablename__ = "categoria"
    __table_args__ = (
        db.UniqueConstraint("id_usuario", "nombre", name="uq_categoria_usuario_nombre"),
    )

    id_categoria = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    nombre = db.Column(db.String(60), nullable=False)
    descripcion = db.Column(db.String(255), nullable=True)
    tipo = db.Column(
        db.Enum(*TIPOS_CATEGORIA, name="tipo_categoria"),
        nullable=False,
        default="gasto",
        server_default="gasto",
    )

    usuario = db.relationship("Usuario", back_populates="categorias")

    # Un ingreso puede quedar sin categoría (la BD pone NULL al borrarla).
    ingresos = db.relationship("Ingreso", back_populates="categoria")
    # Un gasto SIEMPRE necesita categoría: la BD bloquea (RESTRICT) el borrado
    # de una categoría con gastos; el ORM no intenta tocar esas filas.
    gastos = db.relationship(
        "Gasto", back_populates="categoria", passive_deletes="all"
    )

    @property
    def tiene_gastos(self) -> bool:
        """True si hay gastos asociados (en ese caso no se puede eliminar)."""
        from app.services.categorias_service import categoria_tiene_gastos

        return categoria_tiene_gastos(self.id_categoria)

    @classmethod
    def crear_predeterminadas(cls, usuario) -> list["Categoria"]:
        """Agrega las categorías base a un usuario nuevo (no hace commit)."""
        from app.services.categorias_service import crear_predeterminadas

        return crear_predeterminadas(usuario)

    def __repr__(self) -> str:
        return f"<Categoria {self.id_categoria} {self.nombre}>"
