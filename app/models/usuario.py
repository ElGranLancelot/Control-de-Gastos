"""Modelo USUARIO."""
from flask_login import UserMixin
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from app.constants import MIN_LONGITUD_CONTRASENA
from app.extensions import db, login_manager


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"

    id_usuario = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    apellido = db.Column(db.String(80), nullable=False)
    correo = db.Column(db.String(120), nullable=False, unique=True)
    contrasena = db.Column(db.String(255), nullable=False)  # hash, nunca texto plano
    fecha_registro = db.Column(
        db.DateTime, nullable=False, server_default=db.func.now()
    )

    # Relaciones (si se borra el usuario, se borran sus datos)
    categorias = db.relationship(
        "Categoria",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Categoria.nombre",
    )
    ingresos = db.relationship(
        "Ingreso",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Ingreso.fecha.desc()",
    )
    gastos = db.relationship(
        "Gasto",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Gasto.fecha.desc()",
    )
    reportes = db.relationship(
        "Reporte",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Reporte.fecha.desc()",
    )
    metas = db.relationship(
        "Meta",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Meta.fecha_creacion.desc(), Meta.id_meta.desc()",
    )
    presupuestos = db.relationship(
        "Presupuesto",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )
    recurrentes = db.relationship(
        "Recurrente",
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="Recurrente.proxima_fecha.asc(), Recurrente.id_recurrente.desc()",
    )

    # --- Seguridad de la contraseña ---------------------------------------
    def set_password(self, contrasena_plana: str) -> None:
        """Guarda el HASH (con sal) de la contraseña, usando Werkzeug."""
        if not contrasena_plana or len(contrasena_plana) < MIN_LONGITUD_CONTRASENA:
            raise ValueError(
                f"La contraseña debe tener al menos {MIN_LONGITUD_CONTRASENA} caracteres."
            )
        self.contrasena = generate_password_hash(contrasena_plana)

    def check_password(self, contrasena_plana: str) -> bool:
        """Verifica una contraseña contra el hash almacenado."""
        return check_password_hash(self.contrasena, contrasena_plana)

    # --- Utilidades --------------------------------------------------------
    @validates("correo")
    def _normalizar_correo(self, _key, valor: str) -> str:
        return valor.strip().lower()

    def get_id(self) -> str:
        """Flask-Login usa este valor para guardar la sesión."""
        return str(self.id_usuario)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombre} {self.apellido}"

    def __repr__(self) -> str:
        return f"<Usuario {self.id_usuario} {self.correo}>"


@login_manager.user_loader
def cargar_usuario(user_id: str):
    return db.session.get(Usuario, int(user_id))
