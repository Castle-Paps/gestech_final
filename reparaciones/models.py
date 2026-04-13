from django.conf import settings
from django.db import models


class OrdenReparacion(models.Model):
    ESTADO_CHOICES = [
        ('recibido',    'Recibido'),
        ('diagnostico', 'En Diagnóstico'),
        ('en_proceso',  'En Proceso'),
        ('esperando',   'Esperando Repuestos'),
        ('listo',       'Listo para Entregar'),
        ('entregado',   'Entregado'),
        ('sin_reparar', 'Sin Reparar'),
    ]
    PRIORIDAD_CHOICES = [
        ('normal',  'Normal'),
        ('urgente', 'Urgente'),
        ('express', 'Express'),
    ]

    numero_or         = models.CharField(max_length=20, unique=True)
    cliente           = models.ForeignKey('ventas.Cliente', on_delete=models.PROTECT, related_name='reparaciones')
    tecnico           = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reparaciones_asignadas')
    recibido_por      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='reparaciones_recibidas')
    estado            = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='recibido')
    prioridad         = models.CharField(max_length=10, choices=PRIORIDAD_CHOICES, default='normal')

    # Equipo
    tipo_equipo       = models.CharField(max_length=100)
    marca             = models.CharField(max_length=100, blank=True)
    modelo            = models.CharField(max_length=100, blank=True)
    serie             = models.CharField(max_length=100, blank=True)
    descripcion_falla = models.TextField()
    accesorios        = models.TextField(blank=True)
    observaciones     = models.TextField(blank=True)

    # Diagnóstico y trabajo
    diagnostico       = models.TextField(blank=True)
    trabajo_realizado = models.TextField(blank=True)

    # Costos
    costo_mano_obra   = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    costo_piezas      = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total             = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    fecha_ingreso    = models.DateTimeField(auto_now_add=True)
    fecha_prometida  = models.DateField(null=True, blank=True)
    fecha_entrega    = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'ordenes_reparacion'
        ordering = ['-fecha_ingreso']

    def __str__(self):
        return f'{self.numero_or} — {self.cliente.nombre}'

    def recalcular_total(self):
        self.costo_piezas = sum(p.precio_unitario * p.cantidad for p in self.piezas.all())
        self.total = self.costo_mano_obra + self.costo_piezas
        self.save(update_fields=['costo_piezas', 'total'])


class PiezaUsada(models.Model):
    orden           = models.ForeignKey(OrdenReparacion, on_delete=models.CASCADE, related_name='piezas')
    producto        = models.ForeignKey('catalogo.Producto', on_delete=models.PROTECT)
    cantidad        = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'piezas_usadas'

    def __str__(self):
        return f'{self.producto.nombre} x {self.cantidad}'


class ComprobanteReparacion(models.Model):
    TIPO_CHOICES = [
        ('boleta',  'Boleta'),
        ('factura', 'Factura'),
        ('ticket',  'Ticket'),
    ]
    ESTADO_CHOICES = [
        ('emitido', 'Emitido'),
        ('anulado', 'Anulado'),
    ]

    orden            = models.OneToOneField(OrdenReparacion, on_delete=models.PROTECT, related_name='comprobante')
    tipo_comprobante = models.CharField(max_length=10, choices=TIPO_CHOICES)
    serie            = models.CharField(max_length=10)
    numero           = models.CharField(max_length=10)
    monto_total      = models.DecimalField(max_digits=10, decimal_places=2)
    estado           = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='emitido')
    fecha_emision    = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table        = 'comprobantes_reparacion'
        unique_together = ('tipo_comprobante', 'serie', 'numero')

    def __str__(self):
        return f'{self.tipo_comprobante} {self.serie}-{self.numero}'
