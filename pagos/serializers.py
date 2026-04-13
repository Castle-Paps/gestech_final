from rest_framework import serializers
from .models import PagoPayPal


class PagoPayPalSerializer(serializers.ModelSerializer):
    venta_numero = serializers.CharField(source='venta.numero_venta', read_only=True)

    class Meta:
        model  = PagoPayPal
        fields = [
            'id', 'venta', 'venta_numero',
            'pp_order_id', 'pp_capture_id',
            'estado', 'monto', 'moneda',
            'creado_en', 'actualizado_en',
        ]
        read_only_fields = fields