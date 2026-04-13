from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse


def api_root(request):
    return JsonResponse({
        'sistema':  'GesTech ERP',
        'version':  '2.0.0',
        'endpoints': {
            'auth':         '/api/auth/',
            'catalogo':     '/api/catalogo/',
            'inventario':   '/api/inventario/',
            'compras':      '/api/compras/',
            'ventas':       '/api/ventas/',
            'reparaciones': '/api/reparaciones/',
            'pagos':        '/api/pagos/',
            'finanzas':     '/api/finanzas/',
            'admin':        '/admin/',
        },
    })


urlpatterns = [
    path('',                         api_root),
    path('admin/',                   admin.site.urls),
    path('api/auth/',                include('usuarios.urls')),
    path('api/catalogo/',            include('catalogo.urls')),
    path('api/inventario/',          include('inventario.urls')),
    path('api/compras/',             include('compras.urls')),
    path('api/ventas/',              include('ventas.urls')),
    path('api/reparaciones/',        include('reparaciones.urls')),
    path('api/pagos/',               include('pagos.urls')),
    path('api/finanzas/',            include('finanzas.urls')),
]
