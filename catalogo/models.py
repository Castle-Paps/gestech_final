from django.db import models


class CategoriaProducto(models.Model):
    nombre      = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        db_table = 'categorias_producto'

    def __str__(self):
        return self.nombre


class SubcategoriaProducto(models.Model):
    categoria   = models.ForeignKey(CategoriaProducto, on_delete=models.CASCADE, related_name='subcategorias')
    nombre      = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)

    class Meta:
        db_table        = 'subcategorias_producto'
        unique_together = ('categoria', 'nombre')

    def __str__(self):
        return f'{self.categoria.nombre} › {self.nombre}'


class Producto(models.Model):
    categoria    = models.ForeignKey(CategoriaProducto,    on_delete=models.SET_NULL, null=True, blank=True)
    subcategoria = models.ForeignKey(SubcategoriaProducto, on_delete=models.SET_NULL, null=True, blank=True)
    sku          = models.CharField(max_length=50, unique=True)
    nombre       = models.CharField(max_length=200)
    descripcion  = models.TextField(blank=True)
    marca        = models.CharField(max_length=100, blank=True)
    modelo       = models.CharField(max_length=100, blank=True)
    precio_compra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    precio_venta  = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    es_servicio  = models.BooleanField(default=False, help_text='True para servicios (mano de obra, etc.) que no afectan stock')
    activo       = models.BooleanField(default=True)
    creado_en    = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'productos'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.sku} – {self.nombre}'
