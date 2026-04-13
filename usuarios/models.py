from django.contrib.auth.models import AbstractUser
from django.db import models


class Permiso(models.Model):
    modulo      = models.CharField(max_length=50)
    accion      = models.CharField(max_length=50)
    descripcion = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table        = 'permisos'
        unique_together = ('modulo', 'accion')

    def __str__(self):
        return f'{self.modulo}:{self.accion}'


class Rol(models.Model):
    nombre      = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True)
    activo      = models.BooleanField(default=True)
    permisos    = models.ManyToManyField(Permiso, blank=True, related_name='roles')

    class Meta:
        db_table = 'roles'

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    activo        = models.BooleanField(default=True)
    ultimo_acceso = models.DateTimeField(null=True, blank=True)
    roles         = models.ManyToManyField(Rol, blank=True, related_name='usuarios')

    class Meta:
        db_table = 'usuarios'

    def __str__(self):
        return self.username
