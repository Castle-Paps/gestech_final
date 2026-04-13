# ============================================================
#  catalogo/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test catalogo --settings=gestech.test_settings -v 2
# ============================================================

import pytest
from decimal import Decimal
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from catalogo.models import CategoriaProducto, SubcategoriaProducto, Producto


def crear_usuario(username="admin_cat"):
    return Usuario.objects.create_superuser(username=username, password="Test1234!", email=f"{username}@test.com")

def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestProductoModelo(TestCase):
    """UNITARIO — Modelo Producto"""

    def test_producto_fisico_no_es_servicio_por_defecto(self):
        """Un producto creado sin especificar es_servicio debe tener es_servicio=False."""
        p = Producto.objects.create(sku="P-001", nombre="SSD 1TB", precio_venta=Decimal("220.00"))
        assert p.es_servicio is False
        assert p.activo is True

    def test_sku_unico(self):
        """No se pueden crear dos productos con el mismo SKU."""
        Producto.objects.create(sku="P-DUP", nombre="Original")
        with pytest.raises(Exception):
            Producto.objects.create(sku="P-DUP", nombre="Duplicado")

    def test_str_incluye_sku_y_nombre(self):
        """__str__ debe tener formato 'SKU – Nombre'."""
        p = Producto.objects.create(sku="P-STR", nombre="Teclado Mecánico")
        assert "P-STR" in str(p)
        assert "Teclado Mecánico" in str(p)


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestCategoriaAPI(TestCase):
    """INTEGRAL — /api/catalogo/categorias/"""

    def setUp(self):
        self.client = cliente_jwt(crear_usuario())

    def test_crear_y_listar_categoria(self):
        """POST crea la categoría y luego GET la devuelve en la lista."""
        self.client.post("/api/catalogo/categorias/", {"nombre": "Laptops"})
        resp = self.client.get("/api/catalogo/categorias/")
        assert resp.status_code == status.HTTP_200_OK
        assert any(c["nombre"] == "Laptops" for c in resp.data)

    def test_crear_categoria_sin_nombre_retorna_400(self):
        """POST sin nombre devuelve 400."""
        resp = self.client.post("/api/catalogo/categorias/", {"descripcion": "Sin nombre"})
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_endpoint_requiere_autenticacion(self):
        """Sin JWT devuelve 401."""
        resp = APIClient().get("/api/catalogo/categorias/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestProductoAPI(TestCase):
    """INTEGRAL — /api/catalogo/productos/"""

    def setUp(self):
        self.client = cliente_jwt(crear_usuario("admin_prod"))
        self.cat    = CategoriaProducto.objects.create(nombre="Accesorios")

    def test_crear_producto_exitoso(self):
        """POST con datos válidos crea el producto en BD y devuelve 201."""
        resp = self.client.post("/api/catalogo/productos/", {
            "sku": "ACC-001", "nombre": "Mouse Gamer",
            "precio_compra": "40.00", "precio_venta": "80.00",
            "categoria": self.cat.id,
        })
        assert resp.status_code == status.HTTP_201_CREATED
        assert Producto.objects.filter(sku="ACC-001").exists()

    def test_listar_excluye_productos_inactivos(self):
        """GET solo devuelve productos con activo=True."""
        Producto.objects.create(sku="A-ACT", nombre="Activo",  activo=True)
        Producto.objects.create(sku="A-INA", nombre="Inactivo", activo=False)
        resp = self.client.get("/api/catalogo/productos/")
        nombres = [p["nombre"] for p in resp.data]
        assert "Activo"   in nombres
        assert "Inactivo" not in nombres

    def test_editar_precio_producto(self):
        """PATCH actualiza el precio de venta correctamente."""
        p = Producto.objects.create(sku="P-EDIT", nombre="Parlante", precio_venta=Decimal("50.00"))
        resp = self.client.patch(f"/api/catalogo/productos/{p.pk}/", {"precio_venta": "75.00"})
        assert resp.status_code == status.HTTP_200_OK
        p.refresh_from_db()
        assert p.precio_venta == Decimal("75.00")