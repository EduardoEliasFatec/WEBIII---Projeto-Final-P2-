from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Perfil(models.Model):
    TIPOS_USUARIO = [
        ("administrador", "Administrador"),
        ("cliente", "Cliente"),
    ]

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    tipo_usuario = models.CharField(max_length=20, choices=TIPOS_USUARIO, default="cliente")

    class Meta:
        verbose_name_plural = "Perfis"

    def __str__(self):
        return f"{self.usuario.username} - {self.tipo_usuario}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Administrador precisa de acesso ao painel /admin/
        u = self.usuario
        if self.tipo_usuario == "administrador" and not (u.is_staff and u.is_superuser):
            u.is_staff = u.is_superuser = True
            u.save(update_fields=["is_staff", "is_superuser"])


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def criar_perfil(sender, instance, created, **kwargs):
    if created:
        Perfil.objects.get_or_create(
            usuario=instance,
            defaults={"tipo_usuario": "administrador" if instance.is_superuser else "cliente"},
        )
