"""
Carga datos iniciales de prueba.
Uso: python manage.py shell < seed_data.py
"""
from catalogo.models import CategoriaProducto, SubcategoriaProducto, Producto
from inventario.models import Inventario
from ventas.models import Cliente, MetodoPago
from finanzas.models import CategoriaGasto

print("Cargando datos de prueba...")

# ── Categorías de producto ────────────────────────────────────────────────────
cat_lap,  _ = CategoriaProducto.objects.get_or_create(nombre='Laptops',      defaults={'descripcion': 'Computadoras portátiles'})
cat_pc,   _ = CategoriaProducto.objects.get_or_create(nombre='Computadoras', defaults={'descripcion': 'PCs de escritorio y componentes'})
cat_peri, _ = CategoriaProducto.objects.get_or_create(nombre='Periféricos',  defaults={'descripcion': 'Teclados, ratones, monitores'})
cat_rep,  _ = CategoriaProducto.objects.get_or_create(nombre='Repuestos',    defaults={'descripcion': 'Piezas para reparación'})
cat_serv, _ = CategoriaProducto.objects.get_or_create(nombre='Servicios',    defaults={'descripcion': 'Mano de obra técnica'})
print("  ✓ Categorías")

# ── Subcategorías ─────────────────────────────────────────────────────────────
SubcategoriaProducto.objects.get_or_create(categoria=cat_lap,  nombre='Gaming',     defaults={'descripcion': 'Laptops para juegos'})
SubcategoriaProducto.objects.get_or_create(categoria=cat_lap,  nombre='Empresarial',defaults={'descripcion': 'Laptops para trabajo'})
SubcategoriaProducto.objects.get_or_create(categoria=cat_pc,   nombre='Procesadores')
SubcategoriaProducto.objects.get_or_create(categoria=cat_pc,   nombre='Memorias RAM')
SubcategoriaProducto.objects.get_or_create(categoria=cat_pc,   nombre='Almacenamiento')
SubcategoriaProducto.objects.get_or_create(categoria=cat_peri, nombre='Monitores')
SubcategoriaProducto.objects.get_or_create(categoria=cat_rep,  nombre='Pantallas')
SubcategoriaProducto.objects.get_or_create(categoria=cat_rep,  nombre='Baterías')
print("  ✓ Subcategorías")

# ── Productos ─────────────────────────────────────────────────────────────────
productos = [
    # (sku, nombre, categoria, precio_compra, precio_venta)
    ('LAP-001', 'Laptop Lenovo IdeaPad 3 15"',       cat_lap,  1800, 2299),
    ('LAP-002', 'Laptop HP 15-dy2093dx',             cat_lap,  2100, 2699),
    ('LAP-003', 'Laptop Asus VivoBook 15 OLED',      cat_lap,  2400, 2999),
    ('PC-001',  'Procesador Intel Core i5-12400',    cat_pc,    580,  750),
    ('PC-002',  'Procesador AMD Ryzen 5 5600',       cat_pc,    520,  680),
    ('PC-003',  'RAM Kingston 8GB DDR4 3200MHz',     cat_pc,    120,  165),
    ('PC-004',  'RAM Kingston 16GB DDR4 3200MHz',    cat_pc,    220,  290),
    ('PC-005',  'SSD Kingston 480GB SATA',           cat_pc,    180,  240),
    ('PC-006',  'SSD Samsung 1TB NVMe M.2',          cat_pc,    380,  499),
    ('PER-001', 'Monitor LG 24" Full HD',            cat_peri,  450,  599),
    ('PER-002', 'Teclado Logitech MK270 Inalámbrico',cat_peri,   85,  120),
    ('PER-003', 'Mouse Logitech M170 Inalámbrico',   cat_peri,   40,   65),
    ('REP-001', 'Pantalla Laptop 15.6" FHD',         cat_rep,   180,  290),
    ('REP-002', 'Batería Laptop HP/Lenovo 11.1V',    cat_rep,   120,  199),
    ('REP-003', 'Pasta Térmica Arctic MX-4 4g',      cat_rep,    15,   30),
    ('REP-004', 'Teclado Laptop Lenovo IdeaPad',     cat_rep,    95,  160),
]

for sku, nombre, cat, p_compra, p_venta in productos:
    prod, creado = Producto.objects.get_or_create(
        sku=sku,
        defaults={
            'nombre':        nombre,
            'categoria':     cat,
            'precio_compra': p_compra,
            'precio_venta':  p_venta,
        }
    )
    # Crear registro de inventario con stock inicial
    inv, _ = Inventario.objects.get_or_create(
        producto=prod,
        defaults={'stock_actual': 10, 'stock_minimo': 3}
    )

# Servicio de mano de obra (es_servicio=True → no afecta stock)
Producto.objects.get_or_create(
    sku='SRV-001',
    defaults={
        'nombre':       'Diagnóstico técnico',
        'categoria':    cat_serv,
        'precio_venta': 50,
        'es_servicio':  True,
    }
)
Producto.objects.get_or_create(
    sku='SRV-002',
    defaults={
        'nombre':       'Instalación de sistema operativo',
        'categoria':    cat_serv,
        'precio_venta': 80,
        'es_servicio':  True,
    }
)
print("  ✓ Productos (16 productos + 2 servicios)")

# ── Clientes de prueba ────────────────────────────────────────────────────────
clientes = [
    ('Carlos Quispe Mamani',   '12345678', '987654321', 'carlos@gmail.com'),
    ('Ana Torres Flores',      '87654321', '912345678', 'ana@gmail.com'),
    ('Empresa TechPeru SAC',   '20512345678', '01-4445566', 'compras@techperu.com'),
]
for nombre, dni, tel, email in clientes:
    Cliente.objects.get_or_create(
        dni_ruc=dni,
        defaults={'nombre': nombre, 'telefono': tel, 'email': email}
    )
print("  ✓ Clientes")

# ── Métodos de pago ───────────────────────────────────────────────────────────
for metodo in ['Efectivo', 'PayPal', 'Tarjeta de crédito/débito', 'Transferencia bancaria', 'Yape/Plin']:
    MetodoPago.objects.get_or_create(nombre=metodo)
print("  ✓ Métodos de pago")

# ── Categorías de gasto ───────────────────────────────────────────────────────
for cat in ['Alquiler', 'Servicios (luz/agua/internet)', 'Sueldos', 'Publicidad', 'Insumos de oficina', 'Transporte', 'Otros']:
    CategoriaGasto.objects.get_or_create(nombre=cat)
print("  ✓ Categorías de gasto")

print("\n✅ Datos de prueba cargados correctamente.")
print("   Productos: 18  |  Clientes: 3  |  Métodos de pago: 5")