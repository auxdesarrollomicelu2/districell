import io
import re
import zipfile

import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy.exc import SQLAlchemyError

from app.models import Producto
from app.extensions import db
from app.services.buscador import normalizar_texto


# Columnas que entiende el importador. La clave es el campo del modelo y el
# valor son los encabezados aceptados (sin tildes y en minúsculas).
COLUMNAS = {
    'nombre': ('nombre', 'nombre del telefono'),
    'precio': ('precio',),
    'almacenamiento': ('almacenamiento',),
    'ram': ('ram',),
    'red': ('red',),
    'color': ('color',),
    'vendedor': ('vendedor',),
    'bateria': ('bateria',),
    'estado': ('estado',),
    'codigo': ('codigo',),
}
OBLIGATORIAS = ('nombre', 'precio', 'almacenamiento', 'estado')

# Valores que significan "sin dato" en los campos de texto.
VACIOS = {'', 'n/a', 'na', '-', '--'}

# Campos que se comparan para saber si un producto existente cambió.
CAMPOS_ACTUALIZABLES = ('nombre', 'precio', 'ram', 'red', 'bateria', 'codigo')

FILAS_PARA_BUSCAR_ENCABEZADO = 10

# Texto que se guarda cuando un producto no tiene almacenamiento.
SIN_DATO = 'N/A'

# Encabezados de la plantilla descargable, en orden.
ENCABEZADOS_PLANTILLA = {
    'nombre': 'Nombre', 'precio': 'Precio', 'almacenamiento': 'Almacenamiento',
    'ram': 'RAM', 'red': 'Red', 'color': 'Color', 'vendedor': 'Vendedor',
    'bateria': 'Batería', 'estado': 'Estado', 'codigo': 'Código',
}
EJEMPLO_PLANTILLA = {
    'nombre': 'Xiaomi Poco C71', 'precio': 360000, 'almacenamiento': '64GB',
    'ram': '3GB', 'red': '4G', 'color': 'Negro', 'vendedor': 'foto y video',
    'bateria': 'N/A', 'estado': 'Nuevo', 'codigo': 'PC7164N',
}


def _normalizar(texto):
    """Minúsculas, sin tildes y con espacios simples."""
    return ' '.join(normalizar_texto(texto).split())


def _texto(valor):
    """Convierte una celda a texto limpio, o None si está vacía o es N/A."""
    if valor is None:
        return None
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    texto = ' '.join(str(valor).split())
    return None if texto.lower() in VACIOS else texto


def _precio(valor):
    """Convierte una celda a precio entero en pesos. Lanza ValueError si no es válido."""
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        raise ValueError('falta el precio')
    if isinstance(valor, bool):
        raise ValueError(f'precio no válido: "{valor}"')
    if isinstance(valor, (int, float)):
        if float(valor) != int(valor):
            raise ValueError(f'el precio no puede tener decimales: "{valor}"')
        precio = int(valor)
    else:
        texto = str(valor).replace('$', '').replace(' ', '')
        entero = re.fullmatch(r'(\d+)(?:[.,]0+)?', texto)          # 1150000 o 1150000.0
        con_miles = re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', texto)  # 1.150.000
        if entero:
            precio = int(entero.group(1))
        elif con_miles:
            precio = int(re.sub(r'[.,]', '', texto))
        else:
            raise ValueError(f'precio no válido: "{valor}"')
    if precio <= 0:
        raise ValueError('el precio debe ser mayor que 0')
    return precio


def _clave(nombre_normalizado, almacenamiento, color, estado, vendedor):
    """Identidad de un producto: lo que lo distingue de otra fila del Excel."""
    return (nombre_normalizado, almacenamiento, color, estado, vendedor)


def _buscar_encabezado(hoja):
    """Devuelve (número de fila, {campo: índice de columna}) del encabezado."""
    filas = hoja.iter_rows(max_row=FILAS_PARA_BUSCAR_ENCABEZADO, values_only=True)
    for numero, fila in enumerate(filas, start=1):
        columnas = {}
        for indice, celda in enumerate(fila):
            if celda is None:
                continue
            encabezado = _normalizar(str(celda).replace('*', ''))
            for campo, nombres in COLUMNAS.items():
                if encabezado in nombres and campo not in columnas:
                    columnas[campo] = indice
        if all(campo in columnas for campo in OBLIGATORIAS):
            return numero, columnas
    return None, None


def _celda(fila, columnas, campo):
    """Valor de la columna `campo` en la fila, o None si la columna no existe."""
    indice = columnas.get(campo)
    if indice is None or indice >= len(fila):
        return None
    return fila[indice]


def _resultado(errores=None):
    return {
        "insertados": 0,
        "actualizados": 0,
        "sin_cambios": 0,
        "filas_leidas": 0,
        "errores": errores or [],
    }


def importar_filas(archivo):
    """
    Importar productos desde archivo Excel (.xlsx).

    Cada fila se identifica por nombre + almacenamiento + color + estado + vendedor:
    si no existe se crea, si cambió algún dato se actualiza y si no cambió nada
    no se toca. Las filas con problemas se reportan y no detienen las demás.

    Args:
        archivo: Archivo Excel recibido en el formulario (FileStorage)

    Returns:
        Diccionario con insertados, actualizados, sin_cambios, filas_leidas y
        errores (lista de {"fila": número o None, "mensaje": texto}).
    """
    nombre_archivo = (getattr(archivo, 'filename', '') or '').lower()
    if nombre_archivo.endswith('.xls'):
        return _resultado([{"fila": None, "mensaje": "El formato .xls no es compatible: guarda el archivo como .xlsx e inténtalo de nuevo."}])

    try:
        libro = openpyxl.load_workbook(getattr(archivo, 'stream', archivo), read_only=True, data_only=True)
    except (InvalidFileException, zipfile.BadZipFile, KeyError, OSError):
        return _resultado([{"fila": None, "mensaje": "El archivo no es un Excel .xlsx válido."}])

    try:
        hoja = libro.worksheets[0]
        fila_encabezado, columnas = _buscar_encabezado(hoja)
        if fila_encabezado is None:
            faltantes = ', '.join(c.capitalize() for c in OBLIGATORIAS)
            return _resultado([{"fila": None, "mensaje": f"No se encontró la fila de encabezados. Las columnas obligatorias son: {faltantes}."}])

        resultado = _resultado()
        existentes = {
            _clave(p.nombre_normalizado, p.almacenamiento, p.color, p.estado, p.vendedor): p
            for p in Producto.query.all()
        }
        vistas = {}  # clave -> número de fila donde apareció primero en el archivo

        for numero, fila in enumerate(
            hoja.iter_rows(min_row=fila_encabezado + 1, values_only=True),
            start=fila_encabezado + 1,
        ):
            if all(_texto(valor) is None for valor in fila):
                continue  # fila vacía
            resultado["filas_leidas"] += 1

            datos = {campo: _texto(_celda(fila, columnas, campo)) for campo in COLUMNAS if campo != 'precio'}
            # Hay equipos sin dato de almacenamiento (vacío o N/A en el Excel)
            datos['almacenamiento'] = datos['almacenamiento'] or SIN_DATO
            faltan = [campo for campo in ('nombre', 'estado') if not datos[campo]]
            problemas = [f"falta {campo}" for campo in faltan]
            try:
                datos['precio'] = _precio(_celda(fila, columnas, 'precio'))
            except ValueError as error:
                problemas.append(str(error))
            if problemas:
                mensaje = '; '.join(problemas)
                resultado["errores"].append({"fila": numero, "mensaje": mensaje[0].upper() + mensaje[1:]})
                continue

            nombre_normalizado = _normalizar(datos['nombre'])
            clave = _clave(nombre_normalizado, datos['almacenamiento'], datos['color'], datos['estado'], datos['vendedor'])
            if clave in vistas:
                resultado["errores"].append({
                    "fila": numero,
                    "mensaje": f"Repetida: tiene el mismo nombre, almacenamiento, color, estado y vendedor que la fila {vistas[clave]}",
                })
                continue
            vistas[clave] = numero

            producto = existentes.get(clave)
            if producto is None:
                db.session.add(Producto(nombre_normalizado=nombre_normalizado, activo=True, **datos))
                resultado["insertados"] += 1
                continue

            # Solo se actualizan las columnas que trae el archivo: una columna
            # ausente no debe borrar lo que ya estaba guardado.
            cambios = {
                campo: datos[campo] for campo in CAMPOS_ACTUALIZABLES
                if campo in columnas and getattr(producto, campo) != datos[campo]
            }
            if not producto.activo:
                cambios['activo'] = True
            if cambios:
                for campo, valor in cambios.items():
                    setattr(producto, campo, valor)
                resultado["actualizados"] += 1
            else:
                resultado["sin_cambios"] += 1

        try:
            db.session.commit()
        except SQLAlchemyError as error:
            db.session.rollback()
            detalle = str(getattr(error, 'orig', error)).splitlines()[0]
            return _resultado([{"fila": None, "mensaje": f"No se guardó ningún cambio: error de base de datos ({detalle})."}])

        return resultado
    finally:
        libro.close()


def generar_plantilla():
    """
    Genera la plantilla Excel de importación.

    Hoja "Productos": solo encabezados (obligatorios resaltados), lista para llenar.
    Hoja "Instrucciones": reglas de llenado y una fila de ejemplo.

    Returns:
        BytesIO con el archivo .xlsx
    """
    libro = openpyxl.Workbook()
    negrita = Font(bold=True)
    relleno_obligatorio = PatternFill('solid', fgColor='EEF2FF')
    relleno_opcional = PatternFill('solid', fgColor='F1F5F9')

    hoja = libro.active
    hoja.title = 'Productos'
    for columna, (campo, titulo) in enumerate(ENCABEZADOS_PLANTILLA.items(), start=1):
        celda = hoja.cell(row=1, column=columna, value=titulo)
        celda.font = negrita
        celda.fill = relleno_obligatorio if campo in OBLIGATORIAS else relleno_opcional
        hoja.column_dimensions[celda.column_letter].width = max(14, len(titulo) + 4)
    hoja.column_dimensions['A'].width = 30
    hoja.freeze_panes = 'A2'

    ayuda = libro.create_sheet('Instrucciones')
    obligatorias = ', '.join(ENCABEZADOS_PLANTILLA[c] for c in OBLIGATORIAS)
    lineas = [
        'Cómo llenar la plantilla',
        '',
        f'1. Columnas obligatorias (resaltadas en la hoja Productos): {obligatorias}.',
        '2. Las demás columnas son opcionales. Puedes dejarlas vacías o escribir N/A.',
        '3. Precio: número entero en pesos, sin decimales. Ejemplo: 360000.',
        '4. Un producto se identifica por Nombre + Almacenamiento + Color + Estado + Vendedor.',
        '   Si ya existe, se actualizan sus datos (precio, RAM, red, batería, código).',
        '   Si no existe, se crea. Si no cambió nada, no se modifica.',
        '5. No repitas la misma combinación dos veces en el archivo.',
        '6. Llena los productos en la hoja "Productos" (la primera hoja), desde la fila 2.',
        '',
        'Ejemplo de fila:',
    ]
    for numero, texto in enumerate(lineas, start=1):
        ayuda.cell(row=numero, column=1, value=texto)
    ayuda['A1'].font = Font(bold=True, size=14)

    fila_titulos = len(lineas) + 1
    for columna, (campo, titulo) in enumerate(ENCABEZADOS_PLANTILLA.items(), start=1):
        ayuda.cell(row=fila_titulos, column=columna, value=titulo).font = negrita
        ayuda.cell(row=fila_titulos + 1, column=columna, value=EJEMPLO_PLANTILLA[campo])
    ayuda.column_dimensions['A'].width = 30

    salida = io.BytesIO()
    libro.save(salida)
    salida.seek(0)
    return salida
