# ============================================================
#  inventario/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test inventario --settings=gestech.test_settings -v 2
# ============================================================

import pytest
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from catalogo.models import Producto
from inventario.models import Inventario, Movimiento
from inventario.services import descontar_stock, aumentar_stock, ajustar_stock


def crear_usuario(username="inv_user"):
    return Usuario.objects.create_superuser(username=username, password="Test1234!", email=f"{username}@test.com")

def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c

def crear_producto(sku="INV-001"):
    return Producto.objects.create(sku=sku, nombre=f"Producto {sku}", precio_venta=50)


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestServiceDescontarStock(TestCase):
    """UNITARIO — inventario.services.descontar_stock()"""

    def setUp(self):
        self.user = crear_usuario()
        self.prod = crear_producto("D-001")
        Inventario.objects.create(producto=self.prod, stock_actual=10)

    def test_descuenta_correctamente(self):
        """descontar_stock reduce el stock_actual en la cantidad indicada."""
        descontar_stock(self.prod, 3, self.user, origen_id=1)
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 7

    def test_lanza_error_si_stock_insuficiente(self):
        """descontar_stock lanza ValueError si la cantidad supera el stock disponible."""
        with pytest.raises(ValueError, match="Stock insuficiente"):
            descontar_stock(self.prod, 999, self.user, origen_id=1)

    def test_registra_movimiento_de_salida(self):
        """Cada descuento debe generar un Movimiento de tipo 'salida' en BD."""
        descontar_stock(self.prod, 2, self.user, origen_id=1)
        mov = Movimiento.objects.get(producto=self.prod)
        assert mov.tipo == "salida"
        assert mov.cantidad == 2
        assert mov.stock_antes == 10
        assert mov.stock_despues == 8


class TestServiceAumentarStock(TestCase):
    """UNITARIO — inventario.services.aumentar_stock()"""

    def setUp(self):
        self.user = crear_usuario("inv_user2")
        self.prod = crear_producto("A-001")
        Inventario.objects.create(producto=self.prod, stock_actual=5)

    def test_aumenta_correctamente(self):
        """aumentar_stock incrementa el stock_actual en la cantidad indicada."""
        aumentar_stock(self.prod, 10, self.user, origen_tipo="compra", origen_id=1)
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 15

    def test_registra_movimiento_entrada(self):
        """El movimiento generado debe ser de tipo 'entrada'."""
        aumentar_stock(self.prod, 5, self.user, origen_tipo="compra", origen_id=1)
        mov = Movimiento.objects.get(producto=self.prod)
        assert mov.tipo == "entrada"


class TestServiceAjustarStock(TestCase):
    """UNITARIO — inventario.services.ajustar_stock()"""

    def setUp(self):
        self.user = crear_usuario("inv_user3")
        self.prod = crear_producto("AJ-001")
        Inventario.objects.create(producto=self.prod, stock_actual=8)

    def test_ajusta_a_valor_exacto(self):
        """ajustar_stock fija el stock_actual al valor enviado, sin importar el anterior."""
        ajustar_stock(self.prod, 15, self.user)
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 15

    def test_registra_movimiento_ajuste(self):
        """El movimiento generado debe ser de tipo 'ajuste'."""
        ajustar_stock(self.prod, 15, self.user)
        mov = Movimiento.objects.get(producto=self.prod)
        assert mov.tipo == "ajuste"


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestInventarioListAPI(TestCase):
    """INTEGRAL — GET /api/inventario/"""

    def setUp(self):
        self.user   = crear_usuario("inv_api")
        self.client = cliente_jwt(self.user)

    def test_lista_inventario(self):
        """GET devuelve todos los registros de inventario."""
        prod = crear_producto("L-001")
        Inventario.objects.create(producto=prod, stock_actual=5)
        resp = self.client.get("/api/inventario/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 1

    def test_filtro_bajo_minimo(self):
        """GET ?bajo_minimo=true devuelve solo productos con stock <= stock_mínimo."""
        p1 = crear_producto("BM-001")
        p2 = crear_producto("BM-002")
        Inventario.objects.create(producto=p1, stock_actual=2,  stock_minimo=5)   # bajo mínimo
        Inventario.objects.create(producto=p2, stock_actual=10, stock_minimo=5)   # normal
        resp = self.client.get("/api/inventario/?bajo_minimo=true")
        assert len(resp.data) == 1
        assert resp.data[0]["producto_sku"] == "BM-001"

    def test_requiere_autenticacion(self):
        """Sin JWT devuelve 401."""
        resp = APIClient().get("/api/inventario/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestInventarioAlertasAPI(TestCase):
    """INTEGRAL — GET /api/inventario/alertas/"""

    def setUp(self):
        self.user   = crear_usuario("inv_alerta")
        self.client = cliente_jwt(self.user)

    def test_alertas_solo_muestra_bajo_minimo(self):
        """El endpoint de alertas solo lista productos bajo su stock mínimo."""
        p1 = crear_producto("AL-001")
        p2 = crear_producto("AL-002")
        Inventario.objects.create(producto=p1, stock_actual=1,  stock_minimo=5)
        Inventario.objects.create(producto=p2, stock_actual=20, stock_minimo=5)
        resp = self.client.get("/api/inventario/alertas/")
        assert resp.status_code == status.HTTP_200_OK
        skus = [i["producto_sku"] for i in resp.data]
        assert "AL-001" in skus
        assert "AL-002" not in skus


class TestAjusteStockAPI(TestCase):
    """INTEGRAL — POST /api/inventario/ajuste/"""

    def setUp(self):
        self.user   = crear_usuario("inv_ajuste")
        self.client = cliente_jwt(self.user)
        self.prod   = crear_producto("AJ-API-001")
        Inventario.objects.create(producto=self.prod, stock_actual=10)

    def test_ajuste_manual_actualiza_stock(self):
        """POST /ajuste/ con cantidad_nueva actualiza el stock en BD."""
        resp = self.client.post("/api/inventario/ajuste/", {
            "producto_id":   self.prod.pk,
            "cantidad_nueva": 25,
            "notas":          "Conteo físico",
        }, format="json")
        assert resp.status_code == status.HTTP_200_OK
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 25