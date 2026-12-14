"""Instancias de extensiones. Se crean aquí y se inicializan en create_app()
para evitar importaciones circulares."""
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()

login_manager = LoginManager()
login_manager.login_view = "auth.login"  # ruta a la que se redirige si no hay sesión
login_manager.login_message = "Inicia sesión para acceder a esta página."
login_manager.login_message_category = "warning"
