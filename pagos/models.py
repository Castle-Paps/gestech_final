from django.db import models


class PagoPayPal(models.Model):
    """
    Registro de cada intento de pago con PayPal para una venta.
    Permite trazabilidad completa: order_id → capture_id → status final.
    """
    ESTADO_CHOICES = [
        ('creado',     'Orden creada'),
        ('aprobado',   'Aprobado por cliente'),
        ('completado', 'Capturado / Cobrado'),
        ('cancelado',  'Cancelado'),
        ('fallido',    'Fallido'),
        ('reembolsado','Reembolsado'),
    ]

    venta       = models.ForeignKey('ventas.Venta', on_delete=models.PROTECT, related_name='pagos_paypal')
    pp_order_id = models.CharField(max_length=100, unique=True)
    pp_capture_id = models.CharField(max_length=100, null=True, blank=True)
    estado      = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='creado')
    monto       = models.DecimalField(max_digits=12, decimal_places=2)
    moneda      = models.CharField(max_length=3, default='PEN')
    creado_en   = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    raw_response = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'pagos_paypal'
        ordering = ['-creado_en']

    def __str__(self):
        return f'PayPal {self.pp_order_id} — {self.estado}'
