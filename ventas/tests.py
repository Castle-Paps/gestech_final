# ============================================================
#  ventas/tests.py
#  Pruebas del módulo Ventas — GesTech ERP
#
#  Cómo correr SOLO este archivo:
#    python manage.py test ventas --settings=gestech.test_settings -v 2
#
#  UNITARIAS   → prueban lógica interna sin HTTP (modelos, helpers)
#  INTEGRALES  → prueban el flujo completo: request → vista → BD → response
# ============================================================

import pytest
from decimal import Decimal
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario
from catalogo.models import Producto, CategoriaProducto
from inventario.models import Inventario
from ventas.models import Cliente, MetodoPago, Venta, DetalleVenta, Recibo
from ventas.views import _siguiente_numero_recibo, _get_venta


# ─────────────────────────────────────────────────────────────
#  Fixtures / helpers reutilizables
# ─────────────────────────────────────────────────────────────

def crear_usuario(username="vendedor1", password="Test1234!"):
    return Usuario.objects.create_user(
        username=username, password=password, email=f"{username}@test.com"
    )

def cliente_jwt(user):
    """APIClient con token JWT listo para usar."""
    client = APIClient()
    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client

def crear_producto(sku="PROD-001", nombre="Mouse Logitech",
                   precio_compra="30.00", precio_venta="60.00",
                   es_servicio=False):
    return Producto.objects.create(
        sku=sku, nombre=nombre,
        precio_compra=Decimal(precio_compra),
        precio_venta=Decimal(precio_venta),
        es_servicio=es_servicio,
        activo=True,
    )

def crear_inventario(producto, stock=20, stock_minimo=5):
    return Inventario.objects.create(
        producto=producto, stock_actual=stock, stock_minimo=stock_minimo
    )


# ═════════════════════════════════════════════════════════════
#  TESTS UNITARIOS
#  → prueban funciones y modelos directamente, sin HTTP
# ═════════════════════════════════════════════════════════════

class TestHelperSiguienteNumeroRecibo(TestCase):
    """UNITARIO — _siguiente_numero_recibo()"""

    def test_primer_recibo_devuelve_00000001(self):
        """Sin recibos previos, el primer número debe ser '00000001'."""
        numero = _siguiente_numero_recibo("boleta", "B001")
        assert numero == "00000001"

    def test_correlativo_incrementa_correctamente(self):
        """Con un recibo existente en '00000005', el siguiente debe ser '00000006'."""
        user = crear_usuario("u_recibo")
        prod = crear_producto("R-001")
        mp   = MetodoPago.objects.create(nombre="Efectivo")
        venta = Venta.objects.create(
            vendedor=user, numero_venta="V-TEST01",
            subtotal=100, igv=18, total=118
        )
        Recibo.objects.create(
            venta=venta, tipo_comprobante="boleta",
            serie="B001", numero="00000005", monto_total=118
        )
        numero = _siguiente_numero_recibo("boleta", "B001")
        assert numero == "00000006"

    def test_series_independientes_entre_si(self):
        """La serie F001 (factura) no interfiere con el correlativo de B001 (boleta)."""
        user = crear_usuario("u_series")
        venta = Venta.objects.create(
            vendedor=user, numero_venta="V-TEST02",
            subtotal=100, igv=18, total=118
        )
        Recibo.objects.create(
            venta=venta, tipo_comprobante="factura",
            serie="F001", numero="00000003", monto_total=118
        )
        # Boleta debe empezar desde 1, independientemente de facturas
        numero = _siguiente_numero_recibo("boleta", "B001")
        assert numero == "00000001"


class TestHelperGetVenta(TestCase):
    """UNITARIO — _get_venta()"""

    def setUp(self):
        self.user = crear_usuario("u_getventa")

    def test_retorna_venta_existente(self):
        """_get_venta() devuelve la venta cuando existe el ID."""
        venta = Venta.objects.create(
            vendedor=self.user, numero_venta="V-X001",
            subtotal=100, igv=18, total=118
        )
        resultado, error = _get_venta(venta.pk)
        assert resultado is not None
        assert error is None
        assert resultado.pk == venta.pk

    def test_retorna_error_cuando_no_existe(self):
        """_get_venta() devuelve None + Response 404 para ID inexistente."""
        resultado, error = _get_venta(99999)
        assert resultado is None
        assert error is not None
        assert error.status_code == 404


class TestModeloCliente(TestCase):
    """UNITARIO — Modelo Cliente"""

    def test_crear_cliente_minimo(self):
        """Cliente se crea solo con nombre (los demás campos son opcionales)."""
        c = Cliente.objects.create(nombre="Juan Pérez")
        assert c.id is not None
        assert c.nombre == "Juan Pérez"
        assert c.email is None

    def test_dni_ruc_es_unico(self):
        """No se pueden crear dos clientes con el mismo DNI/RUC."""
        Cliente.objects.create(nombre="Cliente A", dni_ruc="12345678")
        with pytest.raises(Exception):
            Cliente.objects.create(nombre="Cliente B", dni_ruc="12345678")


class TestModeloVenta(TestCase):
    """UNITARIO — Modelo Venta y sus campos calculados"""

    def setUp(self):
        self.user = crear_usuario("u_venta_modelo")

    def test_estado_inicial_es_pendiente(self):
        """Una venta recién creada debe tener estado 'pendiente'."""
        venta = Venta.objects.create(
            vendedor=self.user, numero_venta="V-EST01",
            subtotal=100, igv=18, total=118
        )
        assert venta.estado == "pendiente"

    def test_numero_venta_es_unico(self):
        """No pueden existir dos ventas con el mismo número."""
        Venta.objects.create(
            vendedor=self.user, numero_venta="V-DUP01",
            subtotal=100, igv=18, total=118
        )
        with pytest.raises(Exception):
            Venta.objects.create(
                vendedor=self.user, numero_venta="V-DUP01",
                subtotal=200, igv=36, total=236
            )

    def test_str_devuelve_numero_venta(self):
        """__str__ del modelo debe ser el número de venta."""
        venta = Venta.objects.create(
            vendedor=self.user, numero_venta="V-STR01",
            subtotal=50, igv=9, total=59
        )
        assert str(venta) == "V-STR01"


class TestModeloMetodoPago(TestCase):
    """UNITARIO — Modelo MetodoPago"""

    def test_crear_metodo_pago(self):
        """MetodoPago se crea con activo=True por defecto."""
        mp = MetodoPago.objects.create(nombre="Yape")
        assert mp.activo is True

    def test_nombre_es_unico(self):
        """No se permiten dos métodos de pago con el mismo nombre."""
        MetodoPago.objects.create(nombre="Efectivo")
        with pytest.raises(Exception):
            MetodoPago.objects.create(nombre="Efectivo")


# ═════════════════════════════════════════════════════════════
#  TESTS INTEGRALES
#  → prueban el flujo completo via HTTP usando el APIClient
# ═════════════════════════════════════════════════════════════

class TestClienteListView(TestCase):
    """INTEGRAL — GET/POST /api/ventas/clientes/"""

    def setUp(self):
        self.user   = crear_usuario("u_clientes")
        self.client = cliente_jwt(self.user)

    def test_get_lista_vacia(self):
        """GET devuelve lista vacía cuando no hay clientes."""
        resp = self.client.get("/api/ventas/clientes/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 0

    def test_get_lista_con_clientes(self):
        """GET devuelve todos los clientes existentes."""
        Cliente.objects.create(nombre="Ana Torres")
        Cliente.objects.create(nombre="Luis Díaz")
        resp = self.client.get("/api/ventas/clientes/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 2

    def test_get_filtro_buscar_por_nombre(self):
        """GET ?buscar=Ana filtra y devuelve solo clientes que coinciden."""
        Cliente.objects.create(nombre="Ana Torres")
        Cliente.objects.create(nombre="Luis Díaz")
        resp = self.client.get("/api/ventas/clientes/?buscar=Ana")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 1
        assert resp.data[0]["nombre"] == "Ana Torres"

    def test_get_filtro_buscar_por_dni(self):
        """GET ?buscar=DNI también busca en el campo dni_ruc."""
        Cliente.objects.create(nombre="Pedro Ruiz", dni_ruc="40123456")
        resp = self.client.get("/api/ventas/clientes/?buscar=40123456")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 1

    def test_post_crea_cliente(self):
        """POST con datos válidos crea el cliente y devuelve 201."""
        resp = self.client.post("/api/ventas/clientes/", {
            "nombre": "María García",
            "email":  "maria@test.com",
        })
        assert resp.status_code == status.HTTP_201_CREATED
        assert Cliente.objects.filter(nombre="María García").exists()

    def test_post_sin_nombre_retorna_400(self):
        """POST sin 'nombre' (campo obligatorio) devuelve 400."""
        resp = self.client.post("/api/ventas/clientes/", {"email": "x@test.com"})
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_sin_jwt_retorna_401(self):
        """Sin token JWT el endpoint devuelve 401."""
        resp = APIClient().get("/api/ventas/clientes/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestClienteDetalleView(TestCase):
    """INTEGRAL — GET/PATCH /api/ventas/clientes/<pk>/"""

    def setUp(self):
        self.user    = crear_usuario("u_clidet")
        self.client  = cliente_jwt(self.user)
        self.cliente = Cliente.objects.create(nombre="Carlos Vega", email="carlos@test.com")

    def test_get_cliente_existente(self):
        """GET de un cliente existente devuelve sus datos y 200."""
        resp = self.client.get(f"/api/ventas/clientes/{self.cliente.pk}/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["nombre"] == "Carlos Vega"

    def test_get_cliente_inexistente_retorna_404(self):
        """GET con ID inexistente devuelve 404."""
        resp = self.client.get("/api/ventas/clientes/99999/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_actualiza_campo(self):
        """PATCH actualiza solo el campo enviado, sin tocar el resto."""
        resp = self.client.patch(
            f"/api/ventas/clientes/{self.cliente.pk}/",
            {"telefono": "987654321"}
        )
        assert resp.status_code == status.HTTP_200_OK
        self.cliente.refresh_from_db()
        assert self.cliente.telefono == "987654321"
        assert self.cliente.nombre == "Carlos Vega"  # sin cambios

    def test_patch_cliente_inexistente_retorna_404(self):
        """PATCH con ID inexistente devuelve 404."""
        resp = self.client.patch("/api/ventas/clientes/99999/", {"nombre": "X"})
        assert resp.status_code == status.HTTP_404_NOT_FOUND


class TestMetodoPagoView(TestCase):
    """INTEGRAL — GET/POST /api/ventas/metodos-pago/"""

    def setUp(self):
        self.user   = crear_usuario("u_metpago")
        self.client = cliente_jwt(self.user)

    def test_get_solo_metodos_activos(self):
        """GET solo devuelve métodos de pago con activo=True."""
        MetodoPago.objects.create(nombre="Efectivo", activo=True)
        MetodoPago.objects.create(nombre="Cheque",   activo=False)
        resp = self.client.get("/api/ventas/metodos-pago/")
        assert resp.status_code == status.HTTP_200_OK
        nombres = [m["nombre"] for m in resp.data]
        assert "Efectivo" in nombres
        assert "Cheque"   not in nombres

    def test_post_crea_metodo(self):
        """POST crea un nuevo método de pago."""
        resp = self.client.post("/api/ventas/metodos-pago/", {"nombre": "Yape"})
        assert resp.status_code == status.HTTP_201_CREATED
        assert MetodoPago.objects.filter(nombre="Yape").exists()


class TestVentaListView(TestCase):
    """INTEGRAL — GET /api/ventas/ con sus 4 filtros"""

    def setUp(self):
        self.user   = crear_usuario("u_ventalist")
        self.client = cliente_jwt(self.user)

    def _crear_venta(self, numero, estado="pendiente", tipo="directa"):
        return Venta.objects.create(
            vendedor=self.user, numero_venta=numero,
            estado=estado, tipo_venta=tipo,
            subtotal=100, igv=18, total=118
        )

    def test_get_lista_todas(self):
        """GET sin filtros devuelve todas las ventas."""
        self._crear_venta("V-L001")
        self._crear_venta("V-L002")
        resp = self.client.get("/api/ventas/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) == 2

    def test_filtro_por_estado(self):
        """GET ?estado=completada filtra correctamente."""
        self._crear_venta("V-F001", estado="completada")
        self._crear_venta("V-F002", estado="pendiente")
        resp = self.client.get("/api/ventas/?estado=completada")
        assert len(resp.data) == 1
        assert resp.data[0]["estado"] == "completada"

    def test_filtro_por_tipo_venta(self):
        """GET ?tipo_venta=ensamblaje filtra correctamente."""
        self._crear_venta("V-T001", tipo="directa")
        self._crear_venta("V-T002", tipo="ensamblaje")
        resp = self.client.get("/api/ventas/?tipo_venta=ensamblaje")
        assert len(resp.data) == 1

    def test_filtro_por_cliente(self):
        """GET ?cliente_id=X devuelve solo las ventas de ese cliente."""
        cli = Cliente.objects.create(nombre="Rosa Flores")
        self._crear_venta("V-C001")
        v = self._crear_venta("V-C002")
        v.cliente = cli; v.save()
        resp = self.client.get(f"/api/ventas/?cliente_id={cli.pk}")
        assert len(resp.data) == 1


class TestCrearVentaView(TestCase):
    """INTEGRAL — POST /api/ventas/crear/  (el flujo más importante)"""

    def setUp(self):
        self.user       = crear_usuario("u_creaventa")
        self.client     = cliente_jwt(self.user)
        self.producto   = crear_producto("MOUSE-001", "Mouse Logitech", "30", "60")
        self.inventario = crear_inventario(self.producto, stock=10)
        self.metodo     = MetodoPago.objects.create(nombre="Efectivo")

    def _payload(self, cantidad=2, precio=None, metodo=None):
        detalle = {"producto_id": self.producto.pk, "cantidad": cantidad}
        if precio:
            detalle["precio_unitario"] = precio
        return {
            "metodo_pago": metodo or self.metodo.pk,
            "detalles": [detalle],
        }

    # ── Camino feliz ──────────────────────────────────────────

    def test_crea_venta_exitosamente(self):
        """POST válido crea la venta, sus detalles y devuelve 201."""
        resp = self.client.post("/api/ventas/crear/", self._payload(), format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert Venta.objects.count() == 1
        assert DetalleVenta.objects.count() == 1

    def test_descuenta_stock_al_crear_venta(self):
        """Crear una venta descuenta el stock del producto vendido."""
        self.client.post("/api/ventas/crear/", self._payload(cantidad=3), format="json")
        self.inventario.refresh_from_db()
        assert self.inventario.stock_actual == 7  # 10 - 3

    def test_calcula_igv_correctamente(self):
        """El total debe ser subtotal * 1.18 cuando no hay descuentos."""
        payload = self._payload(cantidad=1, precio="100.00")
        resp = self.client.post("/api/ventas/crear/", payload, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert Decimal(resp.data["subtotal"]) == Decimal("100.00")
        assert Decimal(resp.data["igv"])      == Decimal("18.00")
        assert Decimal(resp.data["total"])    == Decimal("118.00")

    def test_usa_precio_del_producto_si_no_se_envia(self):
        """Si no se envía precio_unitario, usa precio_venta del producto."""
        resp = self.client.post("/api/ventas/crear/", self._payload(cantidad=1), format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        detalle = resp.data["detalles"][0]
        assert Decimal(detalle["precio_unitario"]) == self.producto.precio_venta

    def test_aplica_descuento_general(self):
        """El descuento general se resta del subtotal antes de calcular IGV."""
        payload = {
            "descuento": "10.00",
            "detalles": [{"producto_id": self.producto.pk, "cantidad": 1,
                          "precio_unitario": "100.00"}]
        }
        resp = self.client.post("/api/ventas/crear/", payload, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        # (100 - 10) * 1.18 = 106.20
        assert Decimal(resp.data["total"]) == Decimal("106.20")

    def test_venta_con_cliente(self):
        """POST con cliente_id asocia el cliente a la venta."""
        cli  = Cliente.objects.create(nombre="Felipe")
        payload = self._payload()
        payload["cliente"] = cli.pk
        resp = self.client.post("/api/ventas/crear/", payload, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert resp.data["cliente"] == cli.pk

    # ── Casos de error ────────────────────────────────────────

    def test_falla_si_no_hay_detalles(self):
        """POST sin 'detalles' devuelve 400."""
        resp = self.client.post("/api/ventas/crear/",
                                {"metodo_pago": self.metodo.pk, "detalles": []},
                                format="json")
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_falla_si_stock_insuficiente(self):
        """POST con cantidad mayor al stock disponible devuelve 400 y hace rollback."""
        with pytest.raises(Exception):
            self.client.post("/api/ventas/crear/",
                             self._payload(cantidad=999), format="json")
        # El rollback debe preservar los datos originales
        assert Venta.objects.count() == 0
        self.inventario.refresh_from_db()
        assert self.inventario.stock_actual == 10

    def test_falla_con_producto_inactivo(self):
        """POST con producto inactivo devuelve 404."""
        self.producto.activo = False
        self.producto.save()
        resp = self.client.post("/api/ventas/crear/", self._payload(), format="json")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_falla_con_producto_inexistente(self):
        """POST con producto_id que no existe devuelve 404."""
        payload = {"detalles": [{"producto_id": 99999, "cantidad": 1}]}
        resp = self.client.post("/api/ventas/crear/", payload, format="json")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_falla_con_metodo_pago_inactivo(self):
        """POST con método de pago inactivo devuelve 404."""
        mp_inactivo = MetodoPago.objects.create(nombre="Deprecated", activo=False)
        resp = self.client.post("/api/ventas/crear/",
                                self._payload(metodo=mp_inactivo.pk), format="json")
        assert resp.status_code == status.HTTP_404_NOT_FOUND


class TestVentaDetalleView(TestCase):
    """INTEGRAL — GET + PATCH (anular) /api/ventas/<pk>/"""

    def setUp(self):
        self.user       = crear_usuario("u_ventadet")
        self.client     = cliente_jwt(self.user)
        self.producto   = crear_producto("KB-001", "Teclado Mecánico", "80", "150")
        self.inventario = crear_inventario(self.producto, stock=5)
        # Crear una venta con un detalle directamente en BD (sin pasar por la API)
        self.venta = Venta.objects.create(
            vendedor=self.user, numero_venta="V-DET01",
            subtotal=150, igv=27, total=177
        )
        DetalleVenta.objects.create(
            venta=self.venta, producto=self.producto,
            cantidad=2, precio_unitario=Decimal("150"), subtotal=Decimal("300")
        )

    def test_get_detalle_venta(self):
        """GET devuelve todos los datos de la venta incluyendo detalles."""
        resp = self.client.get(f"/api/ventas/{self.venta.pk}/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["numero_venta"] == "V-DET01"
        assert len(resp.data["detalles"]) == 1

    def test_get_venta_inexistente_retorna_404(self):
        """GET con ID que no existe devuelve 404."""
        resp = self.client.get("/api/ventas/99999/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_anula_venta(self):
        """PATCH con estado=anulada cambia el estado de la venta."""
        resp = self.client.patch(
            f"/api/ventas/{self.venta.pk}/",
            {"estado": "anulada", "motivo": "Error de caja"},
            format="json"
        )
        assert resp.status_code == status.HTTP_200_OK
        self.venta.refresh_from_db()
        assert self.venta.estado == "anulada"

    def test_anular_devuelve_stock(self):
        """Al anular, el stock de cada producto del detalle se restituye."""
        stock_antes = self.inventario.stock_actual
        self.client.patch(
            f"/api/ventas/{self.venta.pk}/",
            {"estado": "anulada"},
            format="json"
        )
        self.inventario.refresh_from_db()
        assert self.inventario.stock_actual == stock_antes + 2

    def test_anular_venta_ya_anulada_retorna_400(self):
        """Intentar anular una venta que ya está anulada devuelve 400."""
        self.venta.estado = "anulada"
        self.venta.save()
        resp = self.client.patch(
            f"/api/ventas/{self.venta.pk}/",
            {"estado": "anulada"},
            format="json"
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_patch_sin_estado_retorna_400(self):
        """PATCH con body vacío o sin estado devuelve 400."""
        resp = self.client.patch(f"/api/ventas/{self.venta.pk}/", {}, format="json")
        assert resp.status_code == status.HTTP_400_BAD_REQUEST


class TestReciboView(TestCase):
    """INTEGRAL — POST/GET /api/ventas/<venta_id>/recibo/"""

    def setUp(self):
        self.user   = crear_usuario("u_recibo")
        self.client = cliente_jwt(self.user)
        self.venta  = Venta.objects.create(
            vendedor=self.user, numero_venta="V-REC01",
            estado="pendiente", subtotal=100, igv=18, total=118
        )

    def test_emitir_recibo_tipo_ticket(self):
        """POST crea un recibo de tipo 'ticket' y devuelve 201."""
        resp = self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "ticket"},
            format="json"
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert Recibo.objects.filter(venta=self.venta).exists()

    def test_emitir_recibo_marca_venta_completada(self):
        """Emitir recibo cambia el estado de la venta de pendiente a completada."""
        self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "boleta"},
            format="json"
        )
        self.venta.refresh_from_db()
        assert self.venta.estado == "completada"

    def test_recibo_usa_serie_correcta_por_tipo(self):
        """El recibo asigna automáticamente la serie según el tipo de comprobante."""
        resp = self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "factura"},
            format="json"
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert resp.data["serie"] == "F001"

    def test_no_permite_dos_recibos_para_misma_venta(self):
        """Emitir un segundo recibo para la misma venta devuelve 400."""
        self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "ticket"}, format="json"
        )
        resp2 = self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "ticket"}, format="json"
        )
        assert resp2.status_code == status.HTTP_400_BAD_REQUEST

    def test_no_permite_recibo_de_venta_anulada(self):
        """POST para una venta anulada devuelve 400."""
        self.venta.estado = "anulada"
        self.venta.save()
        resp = self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "ticket"}, format="json"
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_tipo_comprobante_invalido_retorna_400(self):
        """POST con tipo_comprobante no permitido devuelve 400."""
        resp = self.client.post(
            f"/api/ventas/{self.venta.pk}/recibo/",
            {"tipo_comprobante": "nota_de_credito"}, format="json"
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_get_recibo_existente(self):
        """GET devuelve el recibo de la venta si ya fue emitido."""
        Recibo.objects.create(
            venta=self.venta, tipo_comprobante="boleta",
            serie="B001", numero="00000001", monto_total=118
        )
        resp = self.client.get(f"/api/ventas/{self.venta.pk}/recibo/")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.data["tipo_comprobante"] == "boleta"

    def test_get_retorna_404_si_no_hay_recibo(self):
        """GET devuelve 404 si la venta todavía no tiene recibo."""
        resp = self.client.get(f"/api/ventas/{self.venta.pk}/recibo/")
        assert resp.status_code == status.HTTP_404_NOT_FOUND