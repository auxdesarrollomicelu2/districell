import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuración base de la aplicación Flask."""
    
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'postgresql://localhost/precios_db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
