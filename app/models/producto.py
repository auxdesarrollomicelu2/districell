from datetime import datetime
from app.extensions import db


class Producto(db.Model):
    """Modelo que representa un producto con su precio y características."""
    
    __tablename__ = 'productos'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    nombre_normalizado = db.Column(db.Text, nullable=False, index=True)
    precio = db.Column(db.Integer, nullable=False)
    almacenamiento = db.Column(db.Text, nullable=False)
    ram = db.Column(db.Text)
    red = db.Column(db.Text)
    color = db.Column(db.Text)
    vendedor = db.Column(db.Text)
    bateria = db.Column(db.Text)
    estado = db.Column(db.Text, nullable=False)
    codigo = db.Column(db.Text, nullable=False, unique=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    creado_en = db.Column(db.DateTime(timezone=True), default=datetime.utcnow)
    actualizado_en = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Producto {self.codigo} - {self.nombre}>'
