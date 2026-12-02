# Precios API

API Flask para gestión de precios de productos con importación desde Excel y búsqueda avanzada.

## Stack Tecnológico

- Python 3.11+
- Flask (app factory + blueprints)
- PostgreSQL
- SQLAlchemy (ORM)
- openpyxl (importación Excel)

## Estructura del Proyecto

```
precios-api/
├── app/
│   ├── __init__.py          # Factory de la app
│   ├── config.py            # Configuración
│   ├── extensions.py        # Extensiones (db)
│   ├── models/              # Modelos SQLAlchemy
│   │   ├── __init__.py
│   │   └── producto.py
│   ├── routes/              # Blueprints
│   │   ├── __init__.py
│   │   ├── api.py           # API REST
│   │   └── web.py           # Vistas HTML
│   ├── services/            # Lógica de negocio
│   │   ├── __init__.py
│   │   ├── buscador.py
│   │   └── importador.py
│   ├── templates/           # Templates Jinja2
│   │   ├── base.html
│   │   ├── productos.html
│   │   └── importar.html
│   └── static/
│       └── css/
│           └── app.css
├── sql/
│   └── schema.sql           # Esquema de base de datos
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

## Configuración Inicial

### 1. Crear entorno virtual

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# En Windows:
venv\Scripts\activate

# En Linux/Mac:
source venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar base de datos

Crear archivo `.env` en la raíz del proyecto (copiar desde `.env.example`):

```env
DATABASE_URL=postgresql://usuario:password@localhost:5432/precios_db
FLASK_ENV=development
SECRET_KEY=tu-clave-secreta-aqui
```

### 4. Crear base de datos

Ejecutar el script SQL en PostgreSQL:

```bash
# Opción 1: Desde psql
psql -U usuario -d precios_db -f sql/schema.sql

# Opción 2: Desde pgAdmin
# Abrir pgAdmin, conectar a la base de datos y ejecutar sql/schema.sql
```

## Ejecutar la Aplicación

```bash
# Desde la raíz del proyecto
flask --app run run

# O directamente con Python
python run.py
```

La aplicación estará disponible en `http://localhost:5000`

## Endpoints

### API REST

- `GET /api/v1/health` - Health check
- `GET /api/v1/precios` - Obtener lista de precios (con query param `?q=`)
- `POST /api/v1/importar` - Importar productos desde Excel

### Interfaz Web

- `GET /` - Redirige a productos
- `GET /productos` - Listado de productos con búsqueda
- `GET /importar` - Formulario de importación
- `POST /importar` - Procesar archivo Excel

## Desarrollo

### Tabla productos

Columnas principales:
- `id` - Serial primary key
- `clave_unica` - Identificador único (UNIQUE)
- `nombre` - Nombre del producto
- `nombre_normalizado` - Nombre sin acentos (indexado)
- `precio` - Precio en integer
- `almacenamiento`, `ram`, `red`, `color`, `vendedor`, `bateria` - Características
- `estado` - Estado del producto
- `codigo` - Código del producto
- `activo` - Boolean para borrado lógico
- `creado_en`, `actualizado_en` - Timestamps

## Próximos Pasos

1. Implementar lógica de búsqueda en `app/services/buscador.py`
2. Implementar lógica de importación Excel en `app/services/importador.py`
3. Agregar validaciones y manejo de errores
4. Implementar paginación en listados
5. Agregar tests unitarios e integración
