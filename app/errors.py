"""Manejadores globales de errores HTTP (403, 404, 500)."""
from flask import Flask, render_template, request

from app.extensions import db

_ERRORES_HTTP = {
    403: (
        "Acceso denegado",
        "No tienes permiso para acceder a esta página.",
    ),
    404: (
        "Página no encontrada",
        "La ruta que buscas no existe o fue movida.",
    ),
    500: (
        "Ocurrió un error inesperado",
        "No pudimos completar tu solicitud. Intenta de nuevo en unos momentos.",
    ),
}


def register_error_handlers(app: Flask) -> None:
    """Registra los manejadores para errores HTTP comunes."""
    for codigo, (titulo, descripcion) in _ERRORES_HTTP.items():
        app.register_error_handler(
            codigo, _crear_manejador(codigo, titulo, descripcion)
        )


def _crear_manejador(codigo: int, titulo: str, descripcion: str):
    def manejar_error(_error):
        if codigo >= 500:
            db.session.rollback()
        if request.path.startswith("/api/"):
            return {"error": titulo, "codigo": codigo}, codigo
        return (
            render_template(
                "errors/error.html",
                codigo=codigo,
                titulo=titulo,
                descripcion=descripcion,
            ),
            codigo,
        )

    return manejar_error
