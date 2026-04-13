from django.urls import path
from .views import (
    CrearOrdenPayPalView,
    CapturarOrdenPayPalView,
    EstadoPagoView,
    ReembolsarPagoView,
)

urlpatterns = [
    path('<int:venta_id>/crear/',      CrearOrdenPayPalView.as_view(),    name='paypal-crear'),
    path('<int:venta_id>/capturar/',   CapturarOrdenPayPalView.as_view(), name='paypal-capturar'),
    path('<int:venta_id>/estado/',     EstadoPagoView.as_view(),          name='paypal-estado'),
    path('<int:venta_id>/reembolsar/', ReembolsarPagoView.as_view(),      name='paypal-reembolsar'),
]
