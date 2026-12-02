-- Crear tabla productos
CREATE TABLE IF NOT EXISTS productos (
    id SERIAL PRIMARY KEY,
    nombre TEXT NOT NULL,
    nombre_normalizado TEXT NOT NULL,
    precio INTEGER NOT NULL,
    almacenamiento TEXT NOT NULL,
    ram TEXT,
    red TEXT,
    color TEXT,
    vendedor TEXT,
    bateria TEXT,
    estado TEXT NOT NULL,
    codigo TEXT NOT NULL UNIQUE,
    activo BOOLEAN NOT NULL DEFAULT true,
    creado_en TIMESTAMPTZ DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ DEFAULT NOW()
);

-- Crear índice en nombre_normalizado para búsquedas rápidas
CREATE INDEX IF NOT EXISTS idx_productos_nombre_normalizado 
ON productos(nombre_normalizado);

-- Crear índice en codigo para búsquedas
CREATE INDEX IF NOT EXISTS idx_productos_codigo 
ON productos(codigo);

-- Crear índice en activo para filtrar productos activos
CREATE INDEX IF NOT EXISTS idx_productos_activo 
ON productos(activo);

-- Comentarios de documentación
COMMENT ON TABLE productos IS 'Tabla principal de productos con precios y características';
COMMENT ON COLUMN productos.codigo IS 'Código único del producto (clave de negocio)';
COMMENT ON COLUMN productos.nombre_normalizado IS 'Nombre normalizado sin acentos para búsquedas';
COMMENT ON COLUMN productos.precio IS 'Precio en centavos (integer)';
COMMENT ON COLUMN productos.activo IS 'Indica si el producto está activo o fue eliminado lógicamente';
