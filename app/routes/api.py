from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from app.models import Producto
from app.services.buscador import buscar_precios
from app.services.importador import importar_filas

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# America/Bogota es UTC-5 fijo (Colombia no usa horario de verano).
ZONA_BOGOTA = timezone(timedelta(hours=-5), 'America/Bogota')
MAX_GRUPOS = 5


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
    ordenados = sorted(grupos.items(), key=lambda item: item[0][3])
    return ordenados[:MAX_GRUPOS]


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
        200: {"coincidencias", "texto", "actualizado_en"} con hasta 5 grupos
        400: Error si falta el parámetro modelo
    """
    modelo = request.args.get('modelo', '').strip()

    # Validar que el parámetro modelo sea obligatorio
    if not modelo:
        return jsonify({"error": "modelo requerido"}), 400

    # Buscar productos y agruparlos
    resultados = buscar_precios(modelo=modelo)
    grupos = _agrupar_precios(resultados)

    # Fecha más reciente entre los productos de los grupos devueltos
    claves = {clave for clave, _ in grupos}
    fechas = [
        _fecha_bogota(p['actualizado_en'] or p['creado_en'])
        for p in resultados
        if (p['nombre'], p['almacenamiento'], p['estado'], p['precio']) in claves
        and (p['actualizado_en'] or p['creado_en'])
    ]

    return jsonify({
        "coincidencias": len(grupos),
        "texto": "\n".join(_linea_grupo(clave, grupo) for clave, grupo in grupos),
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
