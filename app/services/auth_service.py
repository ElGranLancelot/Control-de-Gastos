"""Servicios de autenticación, perfil y respaldo de usuarios."""
from datetime import date
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Usuario
from app.services.categorias_service import crear_predeterminadas


class CorreoDuplicadoError(Exception):
    """Se lanza cuando se intenta registrar un correo ya existente."""


class ContrasenaIncorrectaError(Exception):
    """Se lanza cuando la contraseña actual no coincide al cambiarla."""


def registrar_usuario(
    nombre: str, apellido: str, correo: str, contrasena: str
) -> Usuario:
    """Crea un usuario nuevo con sus categorías base y confirma la transacción."""
    usuario = Usuario(nombre=nombre, apellido=apellido, correo=correo)
    usuario.set_password(contrasena)
    db.session.add(usuario)
    crear_predeterminadas(usuario)

    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CorreoDuplicadoError(
            "Ese correo ya tiene una cuenta. Inicia sesión."
        ) from exc

    return usuario


def autenticar_usuario(correo: str, contrasena: str) -> Usuario | None:
    """Valida credenciales y devuelve el Usuario si coinciden, o None."""
    usuario = db.session.scalar(db.select(Usuario).filter_by(correo=correo))
    if usuario is not None and usuario.check_password(contrasena):
        return usuario
    return None


def actualizar_perfil_usuario(
    usuario: Usuario, nombre: str, apellido: str
) -> Usuario:
    """Actualiza nombre y apellido del usuario."""
    usuario.nombre = nombre.strip()
    usuario.apellido = apellido.strip()
    db.session.commit()
    return usuario


def cambiar_contrasena_usuario(
    usuario: Usuario, contrasena_actual: str, nueva_contrasena: str
) -> None:
    """Verifica la contraseña actual y actualiza al nuevo hash."""
    if not usuario.check_password(contrasena_actual):
        raise ContrasenaIncorrectaError("La contraseña actual no es correcta.")
    usuario.set_password(nueva_contrasena)
    db.session.commit()


def exportar_respaldo_usuario(usuario: Usuario) -> dict:
    """Genera un respaldo JSON completo de los datos del usuario (sin secretos)."""
    return {
        "generado_en": date.today().isoformat(),
        "usuario": {
            "nombre": usuario.nombre,
            "apellido": usuario.apellido,
            "correo": usuario.correo,
            "fecha_registro": (
                usuario.fecha_registro.isoformat()
                if usuario.fecha_registro
                else None
            ),
        },
        "categorias": [
            {
                "nombre": c.nombre,
                "tipo": c.tipo,
                "descripcion": c.descripcion,
            }
            for c in usuario.categorias
        ],
        "ingresos": [
            {
                "valor": str(i.valor),
                "fecha": i.fecha.isoformat(),
                "categoria": i.categoria.nombre if i.categoria else None,
                "descripcion": i.descripcion,
            }
            for i in usuario.ingresos
        ],
        "gastos": [
            {
                "valor": str(g.valor),
                "fecha": g.fecha.isoformat(),
                "categoria": g.categoria.nombre if g.categoria else None,
                "descripcion": g.descripcion,
            }
            for g in usuario.gastos
        ],
        "presupuestos": [
            {
                "categoria": p.categoria.nombre if p.categoria else None,
                "limite_mensual": str(p.limite_mensual),
            }
            for p in usuario.presupuestos
        ],
        "recurrentes": [
            {
                "tipo": r.tipo,
                "categoria": r.categoria.nombre if r.categoria else None,
                "valor": str(r.valor),
                "frecuencia": r.frecuencia,
                "proxima_fecha": r.proxima_fecha.isoformat(),
                "descripcion": r.descripcion,
            }
            for r in usuario.recurrentes
        ],
        "metas": [
            {
                "nombre": m.nombre,
                "valor_objetivo": str(m.valor_objetivo),
                "frecuencia": m.frecuencia,
                "valor_cuota": str(m.valor_cuota),
                "fecha_inicio": m.fecha_inicio.isoformat(),
                "aportes": [
                    {
                        "valor": str(a.valor),
                        "fecha": a.fecha.isoformat(),
                        "descripcion": a.descripcion,
                    }
                    for a in m.aportes
                ],
            }
            for m in usuario.metas
        ],
    }
