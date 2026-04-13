# ============================================================
#  compras/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test compras --settings=gestech.test_settings -v 2
# ============================================================

import pytest
from decimal import Decimal
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from catalogo.models import Producto
from inventario.models import Inventario
from compras.models import Proveedor, OrdenCompra, DetalleOrdenCompra


def crear_usuario(username="compras_user"):
    return Usuario.objects.create_superuser(username=username, password="Test1234!", email=f"{username}@test.com")

def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c

def crear_producto(sku="C-001"):
    return Producto.objects.create(sku=sku, nombre=f"Prod {sku}", precio_compra=50, precio_venta=100)

def crear_proveedor(nombre="TechDistribuidor"):
    return Proveedor.objects.create(nombre=nombre, ruc="20123456789")


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestProveedorModelo(TestCase):
    """UNITARIO — Modelo Proveedor"""

    def test_proveedor_activo_por_defecto(self):
        """Un proveedor recién creado debe tener activo=True."""
        p = Proveedor.objects.create(nombre="Distribuidor X")
        assert p.activo is True

    def test_ruc_unico(self):
        """No pueden existir dos proveedores con el mismo RUC."""
        Proveedor.objects.create(nombre="A", ruc="20000000001")
        with pytest.raises(Exception):
            Proveedor.objects.create(nombre="B", ruc="20000000001")


class TestOrdenCompraModelo(TestCase):
    """UNITARIO — Modelo OrdenCompra"""

    def setUp(self):
        self.user = crear_usuario()
        self.prov = crear_proveedor()

    def test_estado_inicial_es_borrador(self):
        """Una orden recién creada debe estar en estado 'borrador'."""
        oc = OrdenCompra.objects.create(
            numero_oc="OC-001", proveedor=self.prov,
            solicitado_por=self.user, total=500
        )
        assert oc.estado == "borrador"

    def test_str_es_numero_oc(self):
        """__str__ del modelo debe retornar el número de la orden."""
        oc = OrdenCompra.objects.create(
            numero_oc="OC-STR", proveedor=self.prov,
            solicitado_por=self.user, total=100
        )
        assert str(oc) == "OC-STR"


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestProveedorAPI(TestCase):
    """INTEGRAL — /api/compras/proveedores/"""

    def setUp(self):
        self.user   = crear_usuario("prov_api")
        self.client = cliente_jwt(self.user)

    def test_crear_proveedor(self):
        """POST crea el proveedor y lo devuelve con 201."""
        resp = self.client.post("/api/compras/proveedores/", {
            "nombre": "NuevoDist", "ruc": "20999999999"
        })
        assert resp.status_code == status.HTTP_201_CREATED
        assert Proveedor.objects.filter(nombre="NuevoDist").exists()

    def test_listar_solo_activos(self):
        """GET no muestra proveedores con activo=False."""
        Proveedor.objects.create(nombre="Activo",   activo=True)
        Proveedor.objects.create(nombre="Inactivo", activo=False)
        resp = self.client.get("/api/compras/proveedores/")
        nombres = [p["nombre"] for p in resp.data]
        assert "Activo"   in nombres
        assert "Inactivo" not in nombres

    def test_requiere_autenticacion(self):
        """Sin JWT devuelve 401."""
        resp = APIClient().get("/api/compras/proveedores/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestOrdenCompraAPI(TestCase):
    """INTEGRAL — /api/compras/ordenes/"""

    def setUp(self):
        self.user   = crear_usuario("oc_api")
        self.client = cliente_jwt(self.user)
        self.prov   = crear_proveedor("Dist API")
        self.prod   = crear_producto("OC-P001")

    def test_crear_orden_compra(self):
        """POST crea la orden con sus detalles y devuelve 201."""
        resp = self.client.post("/api/compras/ordenes/", {
            "proveedor": self.prov.pk,
            "detalles": [{"producto": self.prod.pk, "cantidad": 10, "precio_unitario": "50.00"}]
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert OrdenCompra.objects.count() == 1

    def test_listar_ordenes(self):
        """GET devuelve todas las órdenes de compra."""
        OrdenCompra.objects.create(
            numero_oc="OC-L01", proveedor=self.prov,
            solicitado_por=self.user, total=500
        )
        resp = self.client.get("/api/compras/ordenes/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) >= 1

    def test_recepcion_aumenta_stock(self):
        """POST a /recepciones/ con items recibidos incrementa el stock del producto."""
        Inventario.objects.create(producto=self.prod, stock_actual=0)
        # Crear OC y enviarla
        oc = OrdenCompra.objects.create(
            numero_oc="OC-R01", proveedor=self.prov,
            solicitado_por=self.user, estado="enviada", total=500
        )
        doc = DetalleOrdenCompra.objects.create(
            orden=oc, producto=self.prod,
            cantidad=5, precio_unitario=Decimal("50"), subtotal=Decimal("250")
        )
        resp = self.client.post("/api/compras/recepciones/", {
            "orden": oc.pk,
            "detalles": [{"detalle_oc": doc.pk, "cantidad": 5}]
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 5