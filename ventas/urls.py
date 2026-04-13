from django.urls import path
from .views import (
    ClienteListView, ClienteDetalleView,
    MetodoPagoView,
    VentaListView, CrearVentaView, VentaDetalleView,
    ReciboView,
)

urlpatterns = [
    path('clientes/',              ClienteListView.as_view(),    name='clientes'),
    path('clientes/<int:pk>/',     ClienteDetalleView.as_view(), name='cliente-detalle'),
    path('metodos-pago/',          MetodoPagoView.as_view(),     name='metodos-pago'),
    path('',                       VentaListView.as_view(),      name='ventas'),
    path('crear/',                 CrearVentaView.as_view(),     name='crear-venta'),
    path('<int:pk>/',              VentaDetalleView.as_view(),   name='venta-detalle'),
    path('<int:venta_id>/recibo/', ReciboView.as_view(),         name='recibo'),
]
