import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from app.models import Producto
from app.services.buscador import buscar_por_modelo, normalizar_texto
from app.services.importador import importar_filas

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# America/Bogota es UTC-5 fijo (Colombia no usa horario de verano).
ZONA_BOGOTA = timezone(timedelta(hours=-5), 'America/Bogota')
MAX_LINEAS = 15
ORDEN_ESTADOS = ['nuevo', 'exhibicion', 'reacondicionado',
                 'seminuevo grado a plus', 'usado grado a', 'usado']


def _capacidad_gb(almacenamiento):
    """'128GB' -> 128, '1TB' -> 1024, 'N/A' -> 0."""
    m = re.match(r'(\d+)\s*(GB|TB)', almacenamiento, re.IGNORECASE)
    if not m:
        return 0
    return int(m[1]) * (1024 if m[2].upper() == 'TB' else 1)


def _orden(grupo):
    """Orden de las líneas: nombre, capacidad, estado y precio."""
    nombre, almacenamiento, estado, precio = grupo[0]
    estado = normalizar_texto(estado)
    posicion = ORDEN_ESTADOS.index(estado) if estado in ORDEN_ESTADOS else len(ORDEN_ESTADOS)
    return (normalizar_texto(nombre), _capacidad_gb(almacenamiento), posicion, precio)


def _agrupar_precios(productos):
    """Agrupa por (nombre, almacenamiento, estado, precio) reuniendo colores y baterías."""
    grupos = {}
    for p in productos:
        clave = (p['nombre'], p['almacenamiento'], p['estado'], p['precio'])
        grupo = grupos.setdefault(clave, {'colores': [], 'baterias': []})
        if p['color'] and p['color'] not in grupo['colores']:
            grupo['colores'].append(p['color'])
        if p['bateria'] and p['bateria'] not in grupo['baterias']:
            grupo['baterias'].append(p['bateria'])
    return sorted(grupos.items(), key=_orden)


def _linea_grupo(clave, grupo):
    """Arma la línea de texto de un grupo de precios."""
    nombre, almacenamiento, estado, precio = clave
    precio_txt = f'{precio:,}'.replace(',', '.')
    equipo = nombre if almacenamiento == 'N/A' else f'{nombre} {almacenamiento}'
    linea = f'{equipo} ({estado}): ${precio_txt}.'
    if grupo['colores']:
        linea += f" Colores: {', '.join(grupo['colores'])}"
    if grupo['baterias']:
        linea += f" Batería: {', '.join(grupo['baterias'])}"
    return linea


def _fecha_bogota(valor_iso):
    """Convierte una fecha ISO (UTC si no trae zona) a America/Bogota."""
    fecha = datetime.fromisoformat(valor_iso)
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(ZONA_BOGOTA)


@api_bp.route('/health', methods=['GET'])
def health():
    """Endpoint de health check."""
    return jsonify({"estado": "ok"}), 200


@api_bp.route('/precios', methods=['GET'])
def obtener_precios():
    """
    Obtener lista de precios filtrada por modelo.
    
    Query params:
        modelo: Término de búsqueda por nombre del teléfono (obligatorio)
    
    Returns:
        200: {"coincidencias", "texto", "actualizado_en"}; el texto trae hasta
             15 líneas y coincidencias es el total encontrado
        400: Error si falta el parámetro modelo
    """
    modelo = request.args.get('modelo', '').strip()

    # Validar que el parámetro modelo sea obligatorio
    if not modelo:
        return jsonify({"error": "modelo requerido"}), 400

    # Buscar productos y agruparlos
    resultados = buscar_por_modelo(modelo)
    grupos = _agrupar_precios(resultados)
    visibles = grupos[:MAX_LINEAS]

    lineas = [_linea_grupo(clave, grupo) for clave, grupo in visibles]
    if len(grupos) > MAX_LINEAS:
        lineas.append('Hay más opciones; pregunta al cliente cuál busca.')

    # Fecha más reciente entre los productos de las líneas devueltas
    claves = {clave for clave, _ in visibles}
    fechas = [
        _fecha_bogota(p['actualizado_en'] or p['creado_en'])
        for p in resultados
        if (p['nombre'], p['almacenamiento'], p['estado'], p['precio']) in claves
        and (p['actualizado_en'] or p['creado_en'])
    ]

    return jsonify({
        "coincidencias": len(grupos),
        "texto": "\n".join(lineas),
        "actualizado_en": max(fechas).isoformat() if fechas else None
    }), 200


@api_bp.route('/importar', methods=['POST'])
def importar_excel():
    """Importar productos desde archivo Excel."""
    # TODO: implementar lógica de importación
    if 'archivo' not in request.files:
        return jsonify({"error": "No se envió archivo"}), 400
    
    archivo = request.files['archivo']
    resultado = importar_filas(archivo)
    return jsonify(resultado), 200
