# ============================================================
#  finanzas/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test finanzas --settings=gestech.test_settings -v 2
# ============================================================

import pytest
import datetime
from decimal import Decimal
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from finanzas.models import CategoriaGasto, Gasto, CajaDiaria
from finanzas.services import _rango_fechas, reporte_ingresos


def crear_usuario(username="fin_user"):
    return Usuario.objects.create_superuser(username=username, password="Test1234!", email=f"{username}@test.com")

def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestServiceRangoFechas(TestCase):
    """UNITARIO — finanzas.services._rango_fechas()"""

    def test_convierte_strings_a_datetime(self):
        """Strings 'YYYY-MM-DD' deben convertirse a objetos datetime con zona horaria."""
        inicio, fin = _rango_fechas("2025-01-01", "2025-01-31")
        assert inicio.date() == datetime.date(2025, 1, 1)
        assert fin.date()    == datetime.date(2025, 1, 31)

    def test_lanza_error_si_inicio_mayor_que_fin(self):
        """fecha_inicio > fecha_fin debe lanzar ValueError."""
        with pytest.raises(ValueError, match="fecha_inicio no puede ser mayor"):
            _rango_fechas("2025-12-31", "2025-01-01")

    def test_lanza_error_con_formato_invalido(self):
        """Un formato de fecha incorrecto debe lanzar ValueError."""
        with pytest.raises(ValueError, match="Formato de fecha inválido"):
            _rango_fechas("31-01-2025", "31-12-2025")


class TestModeloCajaDiaria(TestCase):
    """UNITARIO — Modelo CajaDiaria"""

    def setUp(self):
        self.user = crear_usuario("caja_model")

    def test_estado_inicial_es_abierta(self):
        """Una caja recién creada debe tener estado 'abierta'."""
        caja = CajaDiaria.objects.create(
            cajero=self.user, fecha=datetime.date.today(), monto_apertura=100
        )
        assert caja.estado == "abierta"

    def test_unique_together_cajero_fecha(self):
        """No puede haber dos cajas para el mismo cajero en el mismo día."""
        hoy = datetime.date.today()
        CajaDiaria.objects.create(cajero=self.user, fecha=hoy, monto_apertura=50)
        with pytest.raises(Exception):
            CajaDiaria.objects.create(cajero=self.user, fecha=hoy, monto_apertura=50)


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestGastoAPI(TestCase):
    """INTEGRAL — /api/finanzas/gastos/"""

    def setUp(self):
        self.user   = crear_usuario("gasto_api")
        self.client = cliente_jwt(self.user)
        self.cat    = CategoriaGasto.objects.create(nombre="Servicios")

    def test_crear_gasto(self):
        """POST crea el gasto correctamente y devuelve 201."""
        resp = self.client.post("/api/finanzas/gastos/", {
            "categoria":  self.cat.pk,
            "descripcion": "Internet mensual",
            "monto":       "150.00",
            "fecha":       "2025-06-01",
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert Gasto.objects.filter(descripcion="Internet mensual").exists()

    def test_listar_gastos(self):
        """GET devuelve todos los gastos registrados."""
        Gasto.objects.create(
            categoria=self.cat, registrado_por=self.user,
            descripcion="Luz", monto=200, fecha="2025-06-01"
        )
        resp = self.client.get("/api/finanzas/gastos/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) >= 1

    def test_requiere_autenticacion(self):
        """Sin JWT devuelve 401."""
        resp = APIClient().get("/api/finanzas/gastos/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestCajaAPI(TestCase):
    """INTEGRAL — /api/finanzas/caja/"""

    def setUp(self):
        self.user   = crear_usuario("caja_api")
        self.client = cliente_jwt(self.user)

    def test_abrir_caja(self):
        """POST /caja/abrir/ crea una caja con estado 'abierta'."""
        resp = self.client.post("/api/finanzas/caja/abrir/", {
            "monto_apertura": "200.00",
            "notas_apertura": "Inicio del día",
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert CajaDiaria.objects.filter(cajero=self.user, estado="abierta").exists()

    def test_cerrar_caja(self):
        """POST /caja/<id>/cerrar/ cambia el estado a 'cerrada'."""
        caja = CajaDiaria.objects.create(
            cajero=self.user, fecha=datetime.date.today(),
            monto_apertura=200, estado="abierta"
        )
        resp = self.client.post(f"/api/finanzas/caja/{caja.pk}/cerrar/", {
            "monto_cierre": "350.00",
        }, format="json")
        assert resp.status_code == status.HTTP_200_OK
        caja.refresh_from_db()
        assert caja.estado == "cerrada"