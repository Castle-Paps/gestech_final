from rest_framework import serializers
from .models import CategoriaProducto, SubcategoriaProducto, Producto


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model  = CategoriaProducto
        fields = ['id', 'nombre', 'descripcion']


class SubcategoriaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model  = SubcategoriaProducto
        fields = ['id', 'categoria', 'categoria_nombre', 'nombre', 'descripcion']


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre    = serializers.CharField(source='categoria.nombre',    read_only=True)
    subcategoria_nombre = serializers.CharField(source='subcategoria.nombre', read_only=True)

    class Meta:
        model  = Producto
        fields = [
            'id', 'sku', 'nombre', 'descripcion', 'marca', 'modelo',
            'categoria', 'categoria_nombre',
            'subcategoria', 'subcategoria_nombre',
            'precio_compra', 'precio_venta',
            'es_servicio', 'activo', 'creado_en', 'actualizado_en',
        ]
        read_only_fields = ['creado_en', 'actualizado_en']
