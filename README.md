# GesTech ERP v2.0

Sistema ERP para tiendas de tecnología y servicio técnico.
**Stack**: Django 4.2 · Django REST Framework · JWT · PayPal SDK REST v2

---

## Módulos

| Módulo | Prefijo API | Descripción |
|---|---|---|
| Autenticación | `/api/auth/` | Login, logout, JWT, roles |
| Catálogo | `/api/catalogo/` | Productos, categorías, subcategorías |
| Inventario | `/api/inventario/` | Stock, movimientos, alertas |
| Compras | `/api/compras/` | Proveedores, órdenes de compra, recepciones |
| Ventas | `/api/ventas/` | Clientes, ventas, recibos |
| Reparaciones | `/api/reparaciones/` | Órdenes de servicio técnico, piezas |
| Pagos PayPal | `/api/pagos/` | Crear orden, capturar, reembolsar |
| Finanzas | `/api/finanzas/` | Gastos, caja diaria, reportes |

---

## Instalación rápida

```bash
# 1. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales de PayPal Sandbox

# 4. Crear la base de datos
python manage.py migrate

# 5. Crear superusuario
python manage.py createsuperuser

# 6. Arrancar
python manage.py runserver
```

---

## Configurar PayPal Sandbox (pruebas)

1. Ir a https://developer.paypal.com/
2. Crear cuenta de desarrollador (gratis)
3. En **My Apps & Credentials** → crear una app en modo Sandbox
4. Copiar **Client ID** y **Secret** al `.env`
5. En **Sandbox Accounts** verás dos cuentas de prueba:
   - **Business** (la tienda — recibe pagos)
   - **Personal** (el comprador — hace los pagos)

### Flujo de pago con PayPal

```
POST /api/pagos/{venta_id}/crear/
→ { "approve_url": "https://www.sandbox.paypal.com/..." }

# Redirigir al cliente a approve_url
# Cliente aprueba en PayPal → redirige a SITE_URL/pago/exitoso?token=ORDER_ID

POST /api/pagos/{venta_id}/capturar/
Body: { "order_id": "ORDER_ID_DE_PAYPAL" }
→ { "capture_id": "...", "mensaje": "Pago completado exitosamente" }
```

---

## Endpoints principales

### Auth
```
POST /api/auth/login/          → { access, refresh, usuario }
POST /api/auth/logout/         → Body: { refresh }
POST /api/auth/refresh/        → Body: { refresh }
GET  /api/auth/perfil/
```

### Catálogo
```
GET/POST   /api/catalogo/productos/
GET/PUT    /api/catalogo/productos/{id}/
GET/POST   /api/catalogo/categorias/
GET/POST   /api/catalogo/subcategorias/
```

### Inventario
```
GET  /api/inventario/              → lista con stock actual
GET  /api/inventario/alertas/      → productos bajo mínimo
POST /api/inventario/ajuste/       → ajuste manual de stock
GET  /api/inventario/movimientos/  → historial completo
```

### Compras
```
POST /api/compras/ordenes/                    → crear OC
GET  /api/compras/ordenes/                    → listar OC
PATCH/DELETE /api/compras/ordenes/{id}/       → actualizar/anular
POST /api/compras/recepciones/                → recepcionar mercancía (actualiza stock)
```

### Ventas
```
POST /api/ventas/crear/              → crear venta (descuenta stock)
GET  /api/ventas/                    → listar ventas
PATCH /api/ventas/{id}/              → anular venta
POST /api/ventas/{id}/recibo/        → emitir recibo
```

### Reparaciones
```
POST /api/reparaciones/              → abrir orden
GET  /api/reparaciones/              → listar órdenes
PATCH /api/reparaciones/{id}/        → actualizar estado/diagnóstico
POST /api/reparaciones/{id}/piezas/  → agregar pieza (descuenta stock)
POST /api/reparaciones/{id}/comprobante/ → emitir comprobante
```

### Pagos PayPal
```
POST /api/pagos/{venta_id}/crear/      → crea orden en PayPal
POST /api/pagos/{venta_id}/capturar/   → cobra el pago
GET  /api/pagos/{venta_id}/estado/     → consulta estado
POST /api/pagos/{venta_id}/reembolsar/ → reembolso total o parcial
```

### Finanzas
```
GET/POST /api/finanzas/gastos/
POST     /api/finanzas/caja/abrir/
POST     /api/finanzas/caja/{id}/cerrar/
GET      /api/finanzas/reportes/resumen/?fecha_inicio=2025-01-01&fecha_fin=2025-01-31
GET      /api/finanzas/reportes/margen/
```

---

## Uso del token JWT

Todas las peticiones (excepto login) requieren el header:
```
Authorization: Bearer <access_token>
```

---

## Para producción

1. `DEBUG=False` en `.env`
2. `SECRET_KEY` con un valor seguro y aleatorio
3. `ALLOWED_HOSTS` con tu dominio real
4. `PAYPAL_SANDBOX=False` + credenciales de producción
5. Cambiar SQLite por MySQL/PostgreSQL
6. `CORS_ALLOW_ALL_ORIGINS=False` + configurar `CORS_ALLOWED_ORIGINS`
