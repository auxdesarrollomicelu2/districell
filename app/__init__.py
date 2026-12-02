from flask import Flask
from app.config import Config
from app.extensions import db


def create_app():
    """Factory para crear la aplicación Flask."""
    
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Inicializar extensiones
    db.init_app(app)
    
    # Registrar blueprints
    from app.routes.api import api_bp
    from app.routes.web import web_bp
    
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)
    
    return app
