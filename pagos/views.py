"""
pagos/views.py
Endpoints de PayPal:
  POST /api/pagos/<venta_id>/crear/      → crea la orden y devuelve approve_url
  POST /api/pagos/<venta_id>/capturar/   → captura el pago tras aprobación
  POST /api/pagos/<venta_id>/reembolsar/ → reembolsa total o parcial
  GET  /api/pagos/<venta_id>/estado/     → consulta estado actual
"""
import logging
from django.db import transaction
from django.db.models import Max
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ventas.models import Venta, Recibo
from .models import PagoPayPal
from . import paypal

logger = logging.getLogger(__name__)


def _get_venta(pk):
    try:
        return Venta.objects.prefetch_related('detalles__producto').get(pk=pk), None
    except Venta.DoesNotExist:
        return None, Response({'error': 'Venta no encontrada'}, status=status.HTTP_404_NOT_FOUND)


class CrearOrdenPayPalView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, venta_id):
        venta, err = _get_venta(venta_id)
        if err:
            return err
        if venta.estado == 'completada':
            return Response({'error': 'Esta venta ya fue pagada'}, status=status.HTTP_400_BAD_REQUEST)
        if venta.estado == 'anulada':
            return Response({'error': 'No se puede pagar una venta anulada'}, status=status.HTTP_400_BAD_REQUEST)

        resultado = paypal.crear_orden(venta)
        if not resultado['ok']:
            return Response(
                {'error': 'No se pudo crear la orden en PayPal', 'detalle': resultado.get('error')},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        venta.pp_order_id = resultado['order_id']
        venta.pp_status   = 'creado'
        venta.save(update_fields=['pp_order_id', 'pp_status'])

        PagoPayPal.objects.update_or_create(
            pp_order_id=resultado['order_id'],
            defaults={
                'venta':        venta,
                'estado':       'creado',
                'monto':        venta.total,
                'raw_response': resultado['raw'],
            },
        )

        return Response({
            'order_id':    resultado['order_id'],
            'approve_url': resultado['approve_url'],
            'monto':       str(venta.total),
            'moneda':      'PEN',
        })


class CapturarOrdenPayPalView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, venta_id):
        venta, err = _get_venta(venta_id)
        if err:
            return err

        order_id = (
            request.data.get('order_id')
            or request.query_params.get('token')
            or venta.pp_order_id
        )
        if not order_id:
            return Response({'error': 'order_id requerido'}, status=status.HTTP_400_BAD_REQUEST)
        if venta.estado == 'completada':
            return Response({'error': 'Esta venta ya fue pagada'}, status=status.HTTP_400_BAD_REQUEST)

        resultado = paypal.capturar_orden(order_id)
        pago_qs   = PagoPayPal.objects.filter(pp_order_id=order_id)

        if not resultado['ok'] or resultado['status'] != 'COMPLETED':
            estado_pp = 'fallido'
            pago_qs.update(estado=estado_pp, raw_response=resultado['raw'])
            venta.pp_status = estado_pp
            venta.save(update_fields=['pp_status'])
            return Response(
                {'error': 'El pago no fue completado', 'status': resultado.get('status')},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )

        capture_id = resultado['capture_id']
        pago_qs.update(pp_capture_id=capture_id, estado='completado', raw_response=resultado['raw'])

        venta.pp_capture_id = capture_id
        venta.pp_status     = 'completado'
        venta.estado        = 'completada'
        venta.save(update_fields=['pp_capture_id', 'pp_status', 'estado'])

        if not hasattr(venta, 'recibo'):
            cliente_nombre = venta.cliente.nombre if venta.cliente else 'Cliente General'
            ultimo = Recibo.objects.filter(tipo_comprobante='ticket', serie='T001') \
                                   .aggregate(max_num=Max('numero'))['max_num']
            numero = str((int(ultimo) + 1) if ultimo else 1).zfill(8)
            Recibo.objects.create(
                venta=venta, tipo_comprobante='ticket', serie='T001',
                numero=numero, cliente_nombre=cliente_nombre, monto_total=venta.total,
            )

        return Response({
            'mensaje':    'Pago completado exitosamente',
            'capture_id': capture_id,
            'venta':      venta.numero_venta,
            'total':      str(venta.total),
        })


class EstadoPagoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venta_id):
        venta, err = _get_venta(venta_id)
        if err:
            return err
        pago = PagoPayPal.objects.filter(venta=venta).order_by('-creado_en').first()
        if not pago:
            return Response({'error': 'No hay pagos registrados'}, status=status.HTTP_404_NOT_FOUND)
        resultado = paypal.consultar_orden(pago.pp_order_id)
        return Response({
            'venta':            venta.numero_venta,
            'estado_venta':     venta.estado,
            'pp_order_id':      pago.pp_order_id,
            'pp_status_local':  pago.estado,
            'pp_status_paypal': resultado.get('status'),
            'capture_id':       pago.pp_capture_id,
            'monto':            str(pago.monto),
        })


class ReembolsarPagoView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, venta_id):
        venta, err = _get_venta(venta_id)
        if err:
            return err
        if venta.estado != 'completada':
            return Response({'error': 'Solo se pueden reembolsar ventas completadas'}, status=status.HTTP_400_BAD_REQUEST)

        pago = PagoPayPal.objects.filter(venta=venta, estado='completado').order_by('-creado_en').first()
        if not pago or not pago.pp_capture_id:
            return Response({'error': 'No se encontró captura de pago para reembolsar'}, status=status.HTTP_404_NOT_FOUND)

        monto     = request.data.get('monto')
        nota      = request.data.get('nota', 'Reembolso solicitado')
        resultado = paypal.reembolsar_captura(pago.pp_capture_id, monto, nota)

        if not resultado['ok']:
            return Response(
                {'error': 'No se pudo procesar el reembolso', 'detalle': resultado.get('raw')},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        pago.estado = 'reembolsado'
        pago.save(update_fields=['estado'])
        venta.estado    = 'anulada'
        venta.pp_status = 'reembolsado'
        venta.save(update_fields=['estado', 'pp_status'])

        return Response({
            'mensaje': 'Reembolso procesado correctamente',
            'venta':   venta.numero_venta,
            'monto':   str(monto) if monto else 'total',
        })
