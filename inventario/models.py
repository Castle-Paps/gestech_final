from django.conf import settings
from django.db import models


class Inventario(models.Model):
    producto            = models.OneToOneField('catalogo.Producto', on_delete=models.CASCADE, related_name='inventario')
    stock_actual        = models.IntegerField(default=0)
    stock_minimo        = models.IntegerField(default=5)
    stock_maximo        = models.IntegerField(null=True, blank=True)
    ubicacion           = models.CharField(max_length=100, blank=True)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'inventario'

    def __str__(self):
        return f'{self.producto.nombre} — stock: {self.stock_actual}'

    def esta_bajo_minimo(self):
        return self.stock_actual <= self.stock_minimo


class Movimiento(models.Model):
    TIPO_CHOICES = [
        ('entrada', 'Entrada'),
        ('salida',  'Salida'),
        ('ajuste',  'Ajuste'),
    ]
    ORIGEN_CHOICES = [
        ('compra',        'Compra'),
        ('venta',         'Venta'),
        ('reparacion',    'Reparación'),
        ('ajuste_manual', 'Ajuste Manual'),
    ]

    producto      = models.ForeignKey('catalogo.Producto', on_delete=models.PROTECT, related_name='movimientos')
    usuario       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    tipo          = models.CharField(max_length=10, choices=TIPO_CHOICES)
    cantidad      = models.IntegerField()
    stock_antes   = models.IntegerField()
    stock_despues = models.IntegerField()
    origen_tipo   = models.CharField(max_length=20, choices=ORIGEN_CHOICES, default='ajuste_manual')
    origen_id     = models.IntegerField(null=True, blank=True)
    fecha         = models.DateTimeField(auto_now_add=True)
    notas         = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'movimientos_inventario'
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.tipo} {self.cantidad} x {self.producto.nombre}'
