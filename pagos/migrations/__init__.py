import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('ventas', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='PagoPayPal',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('pp_order_id', models.CharField(max_length=100, unique=True)),
                ('pp_capture_id', models.CharField(blank=True, max_length=100, null=True)),
                ('estado', models.CharField(choices=[('creado','Orden creada'),('aprobado','Aprobado por cliente'),('completado','Capturado / Cobrado'),('cancelado','Cancelado'),('fallido','Fallido'),('reembolsado','Reembolsado')], default='creado', max_length=20)),
                ('monto', models.DecimalField(decimal_places=2, max_digits=12)),
                ('moneda', models.CharField(default='PEN', max_length=3)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('actualizado_en', models.DateTimeField(auto_now=True)),
                ('raw_response', models.JSONField(blank=True, null=True)),
                ('venta', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='pagos_paypal', to='ventas.venta')),
            ],
            options={'db_table': 'pagos_paypal', 'ordering': ['-creado_en']},
        ),
    ]
