from django.conf import settings
from django.db import models


class Proveedor(models.Model):
    nombre    = models.CharField(max_length=150)
    ruc       = models.CharField(max_length=20, unique=True, null=True, blank=True)
    telefono  = models.CharField(max_length=20, null=True, blank=True)
    email     = models.CharField(max_length=150, null=True, blank=True)
    direccion = models.TextField(null=True, blank=True)
    contacto  = models.CharField(max_length=100, null=True, blank=True)
    activo    = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'proveedores'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class OrdenCompra(models.Model):
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('enviada',  'Enviada'),
        ('recibida', 'Recibida'),
        ('parcial',  'Parcial'),
        ('anulada',  'Anulada'),
    ]

    numero_oc      = models.CharField(max_length=20, unique=True)
    proveedor      = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='ordenes')
    solicitado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    estado         = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='borrador')
    subtotal       = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    igv            = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total          = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notas          = models.TextField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_esperada = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'ordenes_compra'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.numero_oc


class DetalleOrdenCompra(models.Model):
    orden             = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, related_name='detalles')
    producto          = models.ForeignKey('catalogo.Producto', on_delete=models.PROTECT)
    cantidad          = models.IntegerField()
    precio_unitario   = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal          = models.DecimalField(max_digits=12, decimal_places=2)
    cantidad_recibida = models.IntegerField(default=0)

    class Meta:
        db_table = 'detalle_orden_compra'

    def __str__(self):
        return f'{self.producto.nombre} x {self.cantidad}'


class RecepcionCompra(models.Model):
    orden        = models.ForeignKey(OrdenCompra, on_delete=models.PROTECT, related_name='recepciones')
    recibido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    fecha        = models.DateTimeField(auto_now_add=True)
    notas        = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'recepciones_compra'
        ordering = ['-fecha']

    def __str__(self):
        return f'Recepción {self.orden.numero_oc} — {self.fecha.date()}'


class DetalleRecepcion(models.Model):
    recepcion  = models.ForeignKey(RecepcionCompra, on_delete=models.CASCADE, related_name='detalles')
    detalle_oc = models.ForeignKey(DetalleOrdenCompra, on_delete=models.PROTECT)
    cantidad   = models.IntegerField()

    class Meta:
        db_table = 'detalle_recepcion'
