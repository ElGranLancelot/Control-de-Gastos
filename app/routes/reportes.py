"""Rutas de reportes financieros y exportación CSV."""
from datetime import date

from flask import Blueprint, Response, render_template, request
from flask_login import current_user, login_required

from app.constants import ETIQUETAS_TIPO_REPORTE
from app.services.reportes_service import (
    generar_datos_reporte,
    listar_historial_reportes,
    registrar_y_exportar_csv,
)

reportes_bp = Blueprint("reportes", __name__)


def _parsear_fecha(valor: str | None) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


@reportes_bp.get("/")
@login_required
def index():
    """Vista previa de reportes por período o por categoría e historial."""
    tipo = request.args.get("tipo", "periodo")
    desde = _parsear_fecha(request.args.get("desde"))
    hasta = _parsear_fecha(request.args.get("hasta"))

    datos = generar_datos_reporte(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        desde=desde,
        hasta=hasta,
    )
    historial = listar_historial_reportes(current_user.id_usuario)
    return render_template(
        "reportes/index.html",
        datos=datos,
        historial=historial,
        tipos_reporte=ETIQUETAS_TIPO_REPORTE,
    )


@reportes_bp.post("/exportar")
@login_required
def exportar():
    """Registra la exportación en BD y descarga el archivo CSV."""
    tipo = request.form.get("tipo", "periodo")
    desde = _parsear_fecha(request.form.get("desde"))
    hasta = _parsear_fecha(request.form.get("hasta"))

    contenido_csv, nombre_archivo = registrar_y_exportar_csv(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        desde=desde,
        hasta=hasta,
    )
    return Response(
        contenido_csv,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_archivo}"'
        },
    )
