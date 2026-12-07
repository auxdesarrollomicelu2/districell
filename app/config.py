import os
from dotenv import load_dotenv

load_dotenv()


def _database_url():
    """Lee DATABASE_URL y falla con un mensaje claro si no es una URL válida."""
    url = os.getenv('DATABASE_URL')
    if url is None:
        raise RuntimeError('Falta la variable de entorno DATABASE_URL')
    if not url.strip():
        raise RuntimeError('La variable DATABASE_URL existe pero está vacía')
    if url != url.strip():
        raise RuntimeError('DATABASE_URL tiene espacios al inicio o al final')
    if not url.startswith(('postgresql://', 'postgresql+psycopg2://', 'postgres://')):
        # Solo se muestran los primeros caracteres: nunca la contraseña.
        raise RuntimeError(
            f'DATABASE_URL no empieza por postgresql:// (empieza por {url[:14]!r})'
        )
    # Algunos proveedores entregan postgres://, que SQLAlchemy 2 no acepta.
    if url.startswith('postgres://'):
        url = 'postgresql://' + url[len('postgres://'):]
    return url


class Config:
    """Configuración base de la aplicación Flask."""

    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
