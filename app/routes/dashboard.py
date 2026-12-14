"""Panel principal (RF09)."""
from datetime import date

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.services.panel_service import obtener_datos_panel

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/")
@login_required
def index():
    datos = obtener_datos_panel(current_user.id_usuario)
    return render_template("dashboard/index.html", hoy=date.today(), **datos)
