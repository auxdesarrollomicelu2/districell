from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import Producto
from app.services.buscador import buscar_precios
from app.services.importador import importar_filas

web_bp = Blueprint('web', __name__)


@web_bp.route('/')
def index():
    """Página principal - redirige a productos."""
    return redirect(url_for('web.productos'))


@web_bp.route('/productos')
def productos():
    """Página de listado de productos."""
    # TODO: implementar lógica de búsqueda y paginación
    termino = request.args.get('q', '')
    resultados = buscar_precios(termino)
    return render_template('productos.html', productos=resultados, termino=termino)


@web_bp.route('/importar', methods=['GET', 'POST'])
def importar():
    """Página de importación de Excel."""
    if request.method == 'POST':
        # TODO: implementar lógica de importación
        if 'archivo' not in request.files:
            flash('No se seleccionó archivo', 'error')
            return redirect(request.url)
        
        archivo = request.files['archivo']
        if archivo.filename == '':
            flash('No se seleccionó archivo', 'error')
            return redirect(request.url)
        
        resultado = importar_filas(archivo)
        flash(f"Importación completada", 'success')
        return redirect(url_for('web.productos'))
    
    return render_template('importar.html')
