# ============================================================
#  reparaciones/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test reparaciones --settings=gestech.test_settings -v 2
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
from ventas.models import Cliente
from reparaciones.models import OrdenReparacion, PiezaUsada, ComprobanteReparacion


def crear_usuario(username="rep_user"):
    return Usuario.objects.create_superuser(username=username, password="Test1234!", email=f"{username}@test.com")

def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c

def crear_cliente_tienda(nombre="Cliente Reparación"):
    return Cliente.objects.create(nombre=nombre)

def crear_orden(user, cliente, numero="OR-001"):
    return OrdenReparacion.objects.create(
        numero_or=numero, cliente=cliente,
        recibido_por=user, tipo_equipo="Laptop",
        descripcion_falla="No enciende",
    )


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestOrdenReparacionModelo(TestCase):
    """UNITARIO — Modelo OrdenReparacion"""

    def setUp(self):
        self.user    = crear_usuario()
        self.cliente = crear_cliente_tienda()

    def test_estado_inicial_es_recibido(self):
        """Una orden recién creada debe tener estado 'recibido'."""
        orden = crear_orden(self.user, self.cliente)
        assert orden.estado == "recibido"

    def test_prioridad_por_defecto_es_normal(self):
        """Sin especificar prioridad, debe ser 'normal'."""
        orden = crear_orden(self.user, self.cliente, "OR-PRI")
        assert orden.prioridad == "normal"

    def test_recalcular_total_suma_piezas_mas_mano_obra(self):
        """recalcular_total() debe sumar costo_piezas + costo_mano_obra."""
        orden = OrdenReparacion.objects.create(
            numero_or="OR-CALC", cliente=self.cliente,
            recibido_por=self.user, tipo_equipo="PC",
            descripcion_falla="Falla de RAM",
            costo_mano_obra=Decimal("50.00"),
        )
        prod = Producto.objects.create(sku="PIEZA-01", nombre="RAM 8GB", precio_venta=Decimal("80"))
        PiezaUsada.objects.create(
            orden=orden, producto=prod,
            cantidad=2, precio_unitario=Decimal("80.00")
        )
        orden.recalcular_total()
        assert orden.costo_piezas == Decimal("160.00")
        assert orden.total        == Decimal("210.00")  # 160 + 50


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestOrdenReparacionAPI(TestCase):
    """INTEGRAL — /api/reparaciones/"""

    def setUp(self):
        self.user    = crear_usuario("rep_api")
        self.client  = cliente_jwt(self.user)
        self.cliente = crear_cliente_tienda()

    def test_crear_orden_reparacion(self):
        """POST crea la orden y devuelve 201."""
        resp = self.client.post("/api/reparaciones/", {
            "cliente":           self.cliente.pk,
            "tipo_equipo":       "Laptop HP",
            "descripcion_falla": "Pantalla rota",
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert OrdenReparacion.objects.count() == 1

    def test_listar_ordenes(self):
        """GET devuelve todas las órdenes existentes."""
        crear_orden(self.user, self.cliente, "OR-LIST1")
        crear_orden(self.user, self.cliente, "OR-LIST2")
        resp = self.client.get("/api/reparaciones/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 2

    def test_actualizar_estado_orden(self):
        """PATCH cambia el estado y el diagnóstico de la orden."""
        orden = crear_orden(self.user, self.cliente, "OR-UPD")
        resp = self.client.patch(f"/api/reparaciones/{orden.pk}/", {
            "estado":      "diagnostico",
            "diagnostico": "Requiere cambio de pantalla",
        }, format="json")
        assert resp.status_code == status.HTTP_200_OK
        orden.refresh_from_db()
        assert orden.estado      == "diagnostico"
        assert orden.diagnostico == "Requiere cambio de pantalla"


class TestAgregarPiezaAPI(TestCase):
    """INTEGRAL — POST /api/reparaciones/<id>/piezas/"""

    def setUp(self):
        self.user    = crear_usuario("pieza_api")
        self.client  = cliente_jwt(self.user)
        self.cliente = crear_cliente_tienda("CLI-PIEZA")
        self.orden   = crear_orden(self.user, self.cliente, "OR-PIEZA")
        self.prod    = Producto.objects.create(sku="P-RAM", nombre="RAM DDR4 8GB", precio_venta=Decimal("90"))
        Inventario.objects.create(producto=self.prod, stock_actual=5)

    def test_agregar_pieza_descuenta_stock(self):
        """Agregar una pieza a la orden descuenta stock del inventario."""
        self.client.post(f"/api/reparaciones/{self.orden.pk}/piezas/", {
            "producto": self.prod.pk, "cantidad": 1,
        }, format="json")
        inv = Inventario.objects.get(producto=self.prod)
        assert inv.stock_actual == 4

    def test_agregar_pieza_actualiza_costo_orden(self):
        """Después de agregar la pieza, el total de la orden debe aumentar."""
        self.client.post(f"/api/reparaciones/{self.orden.pk}/piezas/", {
            "producto": self.prod.pk, "cantidad": 2,
        }, format="json")
        self.orden.refresh_from_db()
        assert self.orden.costo_piezas > 0