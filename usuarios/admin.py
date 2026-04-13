from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Rol, Permiso


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display  = ['username', 'email', 'first_name', 'last_name', 'activo', 'is_staff']
    list_filter   = ['activo', 'is_staff', 'roles']
    search_fields = ['username', 'email']
    fieldsets     = UserAdmin.fieldsets + (
        ('GesTech', {'fields': ('activo', 'ultimo_acceso', 'roles')}),
    )


@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    list_display  = ['nombre', 'activo', 'descripcion']
    list_filter   = ['activo']
    filter_horizontal = ['permisos']


@admin.register(Permiso)
class PermisoAdmin(admin.ModelAdmin):
    list_display  = ['modulo', 'accion', 'descripcion']
    list_filter   = ['modulo']
    search_fields = ['modulo', 'accion']