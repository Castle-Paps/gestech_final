"""
pagos/paypal.py
Capa de servicio que encapsula toda la comunicación con la API de PayPal.
Usa la API REST v2 (Orders) — compatible con Sandbox y Producción.

Flujo estándar:
  1. crear_orden()      → devuelve order_id + approve_url
  2. (usuario aprueba en PayPal)
  3. capturar_orden()   → confirma el pago y devuelve capture_id
  4. (opcional) reembolsar_captura()
"""
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# ── Configuración dinámica (Sandbox / Producción) ─────────────────────────────

def _base_url() -> str:
    if getattr(settings, 'PAYPAL_SANDBOX', True):
        return 'https://api-m.sandbox.paypal.com'
    return 'https://api-m.paypal.com'


def _get_access_token() -> str:
    """
    Obtiene un access token de PayPal usando las credenciales de la app.
    PayPal tokens duran ~9 h; en producción conviene cachearlos.
    """
    url      = f'{_base_url()}/v1/oauth2/token'
    response = requests.post(
        url,
        auth    = (settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET),
        data    = {'grant_type': 'client_credentials'},
        timeout = 15,
    )
    response.raise_for_status()
    return response.json()['access_token']


def _headers() -> dict:
    return {
        'Authorization': f'Bearer {_get_access_token()}',
        'Content-Type':  'application/json',
    }


# ── Órdenes ───────────────────────────────────────────────────────────────────

def crear_orden(venta) -> dict:
    """
    Crea una orden de pago en PayPal para la venta indicada.

    Retorna:
        {
          'ok':          True/False,
          'order_id':    'ID de la orden en PayPal',
          'approve_url': 'URL para redirigir al cliente',
          'raw':         {...}   (respuesta completa)
        }
    """
    base     = getattr(settings, 'SITE_URL', 'http://localhost:8000')
    items_pp = []

    for detalle in venta.detalles.select_related('producto').all():
        items_pp.append({
            'name':        detalle.producto.nombre[:127],
            'quantity':    str(detalle.cantidad),
            'unit_amount': {
                'currency_code': 'PEN',
                'value':         f'{detalle.precio_unitario:.2f}',
            },
        })

    # PayPal requiere que item_total == suma de (unit_amount * quantity)
    item_total = sum(
        d.precio_unitario * d.cantidad
        for d in venta.detalles.all()
    )

    payload = {
        'intent': 'CAPTURE',
        'purchase_units': [{
            'reference_id':    venta.numero_venta,
            'description':     f'Venta {venta.numero_venta} — GesTech',
            'amount': {
                'currency_code': 'PEN',
                'value':         f'{venta.total:.2f}',
                'breakdown': {
                    'item_total': {
                        'currency_code': 'PEN',
                        'value':         f'{item_total:.2f}',
                    },
                    'discount': {
                        'currency_code': 'PEN',
                        'value':         f'{venta.descuento:.2f}',
                    },
                    'tax_total': {
                        'currency_code': 'PEN',
                        'value':         f'{venta.igv:.2f}',
                    },
                },
            },
            'items': items_pp,
        }],
        'application_context': {
            'brand_name':          'GesTech',
            'locale':              'es-PE',
            'landing_page':        'BILLING',
            'shipping_preference': 'NO_SHIPPING',
            'user_action':         'PAY_NOW',
            'return_url':          f'{base}/pago/exitoso?venta={venta.numero_venta}',
            'cancel_url':          f'{base}/pago/cancelado?venta={venta.numero_venta}',
        },
    }

    try:
        response = requests.post(
            f'{_base_url()}/v2/checkout/orders',
            headers = _headers(),
            json    = payload,
            timeout = 20,
        )
        data = response.json()
    except requests.RequestException as e:
        logger.error('PayPal crear_orden error de red: %s', e)
        return {'ok': False, 'error': str(e), 'order_id': None, 'approve_url': None, 'raw': {}}

    if response.status_code not in (200, 201):
        logger.error('PayPal crear_orden HTTP %s: %s', response.status_code, data)
        return {'ok': False, 'error': data, 'order_id': None, 'approve_url': None, 'raw': data}

    order_id    = data.get('id')
    approve_url = next(
        (link['href'] for link in data.get('links', []) if link.get('rel') == 'approve'),
        None,
    )

    logger.info('PayPal orden creada id=%s venta=%s', order_id, venta.numero_venta)
    return {
        'ok':          True,
        'order_id':    order_id,
        'approve_url': approve_url,
        'raw':         data,
    }


def capturar_orden(order_id: str) -> dict:
    """
    Captura (cobra) una orden ya aprobada por el cliente.

    Retorna:
        {
          'ok':         True/False,
          'capture_id': 'ID de la captura',
          'status':     'COMPLETED' / 'PENDING' / etc.,
          'raw':        {...}
        }
    """
    try:
        response = requests.post(
            f'{_base_url()}/v2/checkout/orders/{order_id}/capture',
            headers = _headers(),
            json    = {},
            timeout = 20,
        )
        data = response.json()
    except requests.RequestException as e:
        logger.error('PayPal capturar_orden error de red: %s', e)
        return {'ok': False, 'error': str(e), 'capture_id': None, 'status': None, 'raw': {}}

    if response.status_code not in (200, 201):
        logger.error('PayPal capturar_orden HTTP %s: %s', response.status_code, data)
        return {'ok': False, 'error': data, 'capture_id': None, 'status': None, 'raw': data}

    # La captura está dentro de purchase_units[0].payments.captures[0]
    captures   = data.get('purchase_units', [{}])[0].get('payments', {}).get('captures', [{}])
    capture    = captures[0] if captures else {}
    capture_id = capture.get('id')
    status     = capture.get('status')   # COMPLETED, PENDING, DECLINED, etc.

    logger.info('PayPal captura id=%s status=%s', capture_id, status)
    return {
        'ok':         response.status_code in (200, 201),
        'capture_id': capture_id,
        'status':     status,
        'raw':        data,
    }


def consultar_orden(order_id: str) -> dict:
    """Consulta el estado actual de una orden de PayPal."""
    try:
        response = requests.get(
            f'{_base_url()}/v2/checkout/orders/{order_id}',
            headers = _headers(),
            timeout = 15,
        )
        data = response.json()
    except requests.RequestException as e:
        return {'ok': False, 'error': str(e), 'status': None, 'raw': {}}

    return {
        'ok':     response.status_code == 200,
        'status': data.get('status'),
        'raw':    data,
    }


def reembolsar_captura(capture_id: str, monto: float = None, nota: str = '') -> dict:
    """
    Reembolsa una captura total o parcialmente.
    Si monto=None → reembolso total.
    """
    payload = {'note_to_payer': nota[:255] if nota else 'Reembolso GesTech'}
    if monto is not None:
        payload['amount'] = {'currency_code': 'PEN', 'value': f'{monto:.2f}'}

    try:
        response = requests.post(
            f'{_base_url()}/v2/payments/captures/{capture_id}/refund',
            headers = _headers(),
            json    = payload,
            timeout = 20,
        )
        data = response.json()
    except requests.RequestException as e:
        logger.error('PayPal reembolso error de red: %s', e)
        return {'ok': False, 'error': str(e), 'raw': {}}

    ok = response.status_code in (200, 201)
    if not ok:
        logger.error('PayPal reembolso HTTP %s: %s', response.status_code, data)
    return {'ok': ok, 'raw': data}
