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
    esquema, separador, resto = url.partition('://')
    # Acepta postgres://, postgresql:// y postgresql+<driver>://
    if not separador or esquema.split('+')[0] not in ('postgres', 'postgresql'):
        # Solo se muestra el esquema o el inicio: nunca la contraseña.
        inicio = f'{esquema}://' if separador else url[:12]
        raise RuntimeError(
            f'DATABASE_URL no es una URL de PostgreSQL (empieza por {inicio!r})'
        )
    # El driver lo define el código (requirements.txt instala psycopg2),
    # no la variable de entorno.
    return f'postgresql+psycopg2://{resto}'


class Config:
    """Configuración base de la aplicación Flask."""

    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
