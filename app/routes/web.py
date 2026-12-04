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
    termino = request.args.get('q', '')
    
    # Si hay término de búsqueda, buscar productos
    if termino and termino.strip():
        resultados = buscar_precios(modelo=termino)
    else:
        # Si no hay búsqueda, mostrar todos los productos activos (limitado a 100)
        from app.models import Producto
        productos_query = Producto.query.filter_by(activo=True).limit(100).all()
        resultados = [{
            'id': p.id,
            'nombre': p.nombre,
            'precio': p.precio,
            'almacenamiento': p.almacenamiento,
            'ram': p.ram,
            'red': p.red,
            'color': p.color,
            'vendedor': p.vendedor,
            'bateria': p.bateria,
            'estado': p.estado,
            'codigo': p.codigo
        } for p in productos_query]
    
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
