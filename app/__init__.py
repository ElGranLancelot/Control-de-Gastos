"""Application Factory del Sistema Web de Control de Gastos Personales."""
import os

from flask import Flask
from flask_login import current_user

from app.config import config_by_name
from app.errors import register_error_handlers
from app.extensions import csrf, db, login_manager, migrate
from app.services.metas_service import obtener_recordatorios_usuario
from app.utils.formato import registrar_filtros_jinja


def create_app(config_name: str | None = None) -> Flask:
    """Crea y configura la aplicación Flask."""
    app = Flask(__name__)

    config_name = config_name or os.getenv("APP_ENV", "development")
    if config_name not in config_by_name:
        raise ValueError(f"Entorno desconocido: '{config_name}'")
    app.config.from_object(config_by_name[config_name])

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Falta SECRET_KEY. Defínela en el archivo .env")

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Importar modelos para que SQLAlchemy/Migrate los reconozcan
    from app import models  # noqa: F401

    register_blueprints(app)
    register_error_handlers(app)
    registrar_filtros_jinja(app)

    @app.context_processor
    def inyectar_recordatorios():
        if current_user.is_authenticated:
            datos = obtener_recordatorios_usuario(current_user.id_usuario)
            return {"metas_atrasadas_count": datos["total_atrasadas"]}
        return {"metas_atrasadas_count": 0}

    @app.get("/health")
    def health():
        """Ruta de verificación rápida (se puede quitar más adelante)."""
        return {"status": "ok"}

    return app


def register_blueprints(app: Flask) -> None:
    """Registra los blueprints de la aplicación."""
    from app.routes.api import api_bp
    from app.routes.auth import auth_bp
    from app.routes.categorias import categorias_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.metas import metas_bp
    from app.routes.movimientos import movimientos_bp
    from app.routes.perfil import perfil_bp
    from app.routes.presupuestos import presupuestos_bp
    from app.routes.recurrentes import recurrentes_bp
    from app.routes.reportes import reportes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(movimientos_bp, url_prefix="/movimientos")
    app.register_blueprint(categorias_bp, url_prefix="/categorias")
    app.register_blueprint(presupuestos_bp, url_prefix="/presupuestos")
    app.register_blueprint(recurrentes_bp, url_prefix="/recurrentes")
    app.register_blueprint(reportes_bp, url_prefix="/reportes")
    app.register_blueprint(metas_bp, url_prefix="/metas")
    app.register_blueprint(perfil_bp, url_prefix="/perfil")
    app.register_blueprint(api_bp, url_prefix="/api")
