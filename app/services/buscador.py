from app.models import Producto
from app.extensions import db
import unicodedata


def normalizar_texto(texto):
    """
    Normaliza un texto eliminando acentos y convirtiéndolo a minúsculas.
    
    Args:
        texto: Texto a normalizar
    
    Returns:
        Texto normalizado sin acentos y en minúsculas
    """
    if not texto:
        return ''
    
    # Eliminar acentos
    texto_sin_acentos = ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )
    
    return texto_sin_acentos.lower().strip()


def buscar_precios(modelo=None):
    """
    Buscar productos por modelo (nombre del teléfono).
    
    Args:
        modelo: Término de búsqueda por nombre/modelo (obligatorio)
    
    Returns:
        Lista de diccionarios con los datos de los productos
    """
    # Validar que modelo sea obligatorio
    if not modelo or not modelo.strip():
        return []
    
    # Normalizar el término de búsqueda
    modelo_normalizado = normalizar_texto(modelo)
    
    # Buscar productos activos cuyo nombre_normalizado contenga el término
    productos = Producto.query.filter(
        Producto.activo == True,
        Producto.nombre_normalizado.ilike(f'%{modelo_normalizado}%')
    ).all()
    
    # Convertir a diccionarios para JSON
    resultado = []
    for producto in productos:
        resultado.append({
            'id': producto.id,
            'nombre': producto.nombre,
            'precio': producto.precio,
            'almacenamiento': producto.almacenamiento,
            'ram': producto.ram,
            'red': producto.red,
            'color': producto.color,
            'vendedor': producto.vendedor,
            'bateria': producto.bateria,
            'estado': producto.estado,
            'codigo': producto.codigo,
            'creado_en': producto.creado_en.isoformat() if producto.creado_en else None,
            'actualizado_en': producto.actualizado_en.isoformat() if producto.actualizado_en else None
        })
    
    return resultado
