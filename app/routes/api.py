from flask import Blueprint, jsonify, request
from app.models import Producto
from app.services.buscador import buscar_precios
from app.services.importador import importar_filas

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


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
        200: Lista de productos encontrados
        400: Error si falta el parámetro modelo
    """
    modelo = request.args.get('modelo', '').strip()
    
    # Validar que el parámetro modelo sea obligatorio
    if not modelo:
        return jsonify({
            "error": "modelo requerido",
            "mensaje": "El parámetro 'modelo' es obligatorio para realizar la búsqueda"
        }), 400
    
    # Buscar productos
    resultados = buscar_precios(modelo=modelo)
    
    return jsonify({
        "total": len(resultados),
        "modelo_buscado": modelo,
        "productos": resultados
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
