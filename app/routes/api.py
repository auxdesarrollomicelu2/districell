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
    """Obtener lista de precios con filtros opcionales."""
    # TODO: implementar lógica de búsqueda y filtrado
    termino = request.args.get('q', '')
    resultados = buscar_precios(termino)
    return jsonify(resultados), 200


@api_bp.route('/importar', methods=['POST'])
def importar_excel():
    """Importar productos desde archivo Excel."""
    # TODO: implementar lógica de importación
    if 'archivo' not in request.files:
        return jsonify({"error": "No se envió archivo"}), 400
    
    archivo = request.files['archivo']
    resultado = importar_filas(archivo)
    return jsonify(resultado), 200
