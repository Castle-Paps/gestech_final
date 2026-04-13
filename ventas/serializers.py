from rest_framework import serializers
from .models import Cliente, MetodoPago, Venta, DetalleVenta, Recibo


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Cliente
        fields = ['id', 'nombre', 'dni_ruc', 'telefono', 'email', 'direccion', 'created_at']
        read_only_fields = ['created_at']


class MetodoPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model  = MetodoPago
        fields = ['id', 'nombre', 'activo']


class DetalleVentaSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source='producto.nombre', read_only=True)
    producto_sku    = serializers.CharField(source='producto.sku',    read_only=True)

    class Meta:
        model  = DetalleVenta
        fields = ['id', 'producto', 'producto_nombre', 'producto_sku',
                  'agrupacion', 'cantidad', 'precio_unitario',
                  'descuento_item', 'subtotal']


class VentaSerializer(serializers.ModelSerializer):
    detalles        = DetalleVentaSerializer(many=True, read_only=True)
    cliente_nombre  = serializers.SerializerMethodField()
    vendedor_nombre = serializers.CharField(source='vendedor.username',     read_only=True)
    metodo_nombre   = serializers.CharField(source='metodo_pago.nombre',    read_only=True)

    class Meta:
        model  = Venta
        fields = ['id', 'numero_venta', 'tipo_venta', 'estado',
                  'cliente', 'cliente_nombre',
                  'vendedor', 'vendedor_nombre',
                  'metodo_pago', 'metodo_nombre',
                  'subtotal', 'descuento', 'igv', 'total',
                  'fecha_venta',
                  'pp_order_id', 'pp_capture_id', 'pp_status',
                  'detalles']

    def get_cliente_nombre(self, obj):
        return obj.cliente.nombre if obj.cliente else None


# ── Input serializers ─────────────────────────────────────────────────────────

class DetalleVentaInputSerializer(serializers.Serializer):
    producto_id     = serializers.IntegerField()
    cantidad        = serializers.IntegerField(min_value=1)
    precio_unitario = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    descuento_item  = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=0)
    agrupacion      = serializers.CharField(required=False, allow_blank=True, default='')


class CrearVentaSerializer(serializers.Serializer):
    cliente     = serializers.IntegerField(required=False, allow_null=True)
    metodo_pago = serializers.IntegerField(required=False, allow_null=True)
    tipo_venta  = serializers.ChoiceField(choices=['directa', 'ensamblaje', 'reparacion'], default='directa')
    descuento   = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=0)
    detalles    = DetalleVentaInputSerializer(many=True)

    def validate_detalles(self, value):
        if not value:
            raise serializers.ValidationError('La venta debe tener al menos un producto.')
        return value


class AnularVentaSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=['anulada'])
    motivo = serializers.CharField(required=False, allow_blank=True)


class ReciboSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Recibo
        fields = ['id', 'venta', 'tipo_comprobante', 'serie', 'numero',
                  'cliente_nombre', 'monto_total', 'estado', 'fecha_emision']
