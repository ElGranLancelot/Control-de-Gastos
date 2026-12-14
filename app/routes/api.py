"""Endpoints JSON de la aplicación."""
from flask import Blueprint
from flask_login import current_user, login_required

from app.services.metas_service import obtener_recordatorios_usuario

api_bp = Blueprint("api", __name__)


@api_bp.get("/recordatorios")
@login_required
def recordatorios():
    """Devuelve las metas con cuotas atrasadas del usuario autenticado."""
    return obtener_recordatorios_usuario(current_user.id_usuario)
