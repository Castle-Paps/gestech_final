# ============================================================
#  usuarios/tests.py  —  3 unitarias + 3 integrales
#  Correr: python manage.py test usuarios --settings=gestech.test_settings -v 2
# ============================================================

import pytest
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from usuarios.models import Usuario, Rol, Permiso


def cliente_jwt(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


# ═══════════════════════════════════════
#  UNITARIAS
# ═══════════════════════════════════════

class TestModeloUsuario(TestCase):
    """UNITARIO — Modelo Usuario"""

    def test_crear_usuario_activo_por_defecto(self):
        """Un usuario recién creado debe tener activo=True."""
        u = Usuario.objects.create_user(username="u1", password="Test1234!")
        assert u.activo is True

    def test_usuario_puede_tener_multiples_roles(self):
        """Un usuario puede tener asignados varios roles simultáneamente."""
        u    = Usuario.objects.create_user(username="u2", password="Test1234!")
        r1   = Rol.objects.create(nombre="Vendedor")
        r2   = Rol.objects.create(nombre="Técnico")
        u.roles.set([r1, r2])
        assert u.roles.count() == 2

    def test_str_es_username(self):
        """__str__ debe devolver el username del usuario."""
        u = Usuario.objects.create_user(username="u3", password="Test1234!")
        assert str(u) == "u3"


class TestModeloRol(TestCase):
    """UNITARIO — Modelo Rol y Permiso"""

    def test_rol_activo_por_defecto(self):
        """Un rol recién creado debe tener activo=True."""
        r = Rol.objects.create(nombre="Cajero")
        assert r.activo is True

    def test_permiso_unique_together(self):
        """No puede haber dos permisos con el mismo módulo y acción."""
        Permiso.objects.create(modulo="ventas", accion="crear")
        with pytest.raises(Exception):
            Permiso.objects.create(modulo="ventas", accion="crear")


# ═══════════════════════════════════════
#  INTEGRALES
# ═══════════════════════════════════════

class TestSetupInicialAPI(TestCase):
    """INTEGRAL — POST /api/auth/setup/"""

    def test_setup_crea_primer_admin(self):
        """Sin usuarios en BD, POST /setup/ crea el primer administrador."""
        resp = APIClient().post("/api/auth/setup/", {
            "username":  "superadmin",
            "password":  "Admin1234!",
            "email":     "admin@gestech.com",
            "first_name": "Admin",
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert Usuario.objects.filter(username="superadmin").exists()

    def test_setup_bloqueado_si_ya_hay_usuarios(self):
        """Si ya existe un usuario, /setup/ devuelve 403."""
        Usuario.objects.create_superuser(username="ya_existe", password="Test1234!")
        resp = APIClient().post("/api/auth/setup/", {
            "username": "otro", "password": "Test1234!"
        }, format="json")
        assert resp.status_code == status.HTTP_403_FORBIDDEN


class TestLoginAPI(TestCase):
    """INTEGRAL — POST /api/auth/login/"""

    def setUp(self):
        self.user = Usuario.objects.create_user(username="vendedor", password="Test1234!")

    def test_login_exitoso_devuelve_tokens(self):
        """Credenciales válidas devuelven access y refresh token."""
        resp = APIClient().post("/api/auth/login/", {
            "username": "vendedor", "password": "Test1234!"
        }, format="json")
        assert resp.status_code == status.HTTP_200_OK
        assert "access"  in resp.data
        assert "refresh" in resp.data

    def test_login_con_credenciales_invalidas_retorna_401(self):
        """Contraseña incorrecta devuelve 401."""
        resp = APIClient().post("/api/auth/login/", {
            "username": "vendedor", "password": "MalPassword"
        }, format="json")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_perfil_requiere_autenticacion(self):
        """GET /api/auth/perfil/ sin JWT devuelve 401."""
        resp = APIClient().get("/api/auth/perfil/")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED


class TestRolesAPI(TestCase):
    """INTEGRAL — /api/auth/roles/"""

    def setUp(self):
        self.user   = Usuario.objects.create_superuser(username="admin_roles", password="Test1234!")
        self.client = cliente_jwt(self.user)

    def test_crear_rol(self):
        """POST crea un nuevo rol y devuelve 201."""
        resp = self.client.post("/api/auth/roles/", {
            "nombre":      "Almacenero",
            "descripcion": "Gestiona inventario",
        }, format="json")
        assert resp.status_code == status.HTTP_201_CREATED
        assert Rol.objects.filter(nombre="Almacenero").exists()

    def test_listar_roles(self):
        """GET devuelve todos los roles registrados."""
        Rol.objects.create(nombre="Vendedor")
        Rol.objects.create(nombre="Técnico")
        resp = self.client.get("/api/auth/roles/")
        assert resp.status_code == status.HTTP_200_OK
        assert len(resp.data) >= 2