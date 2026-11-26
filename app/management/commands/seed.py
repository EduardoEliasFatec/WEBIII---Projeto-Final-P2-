import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from app.models import Categoria


class Command(BaseCommand):
    help = "Cria o administrador (variáveis ADMIN_*) e categorias iniciais."

    def handle(self, *args, **opts):
        user = os.getenv("ADMIN_USER", "admin")
        senha = os.getenv("ADMIN_PASSWORD")
        if senha and not User.objects.filter(username=user).exists():
            User.objects.create_superuser(user, os.getenv("ADMIN_EMAIL", "admin@loja.com"), senha)
            self.stdout.write(self.style.SUCCESS(f"Administrador '{user}' criado."))
        elif not senha:
            self.stdout.write("ADMIN_PASSWORD não definida: administrador não criado.")
        for nome in ("Desenvolvimento", "Design", "Full Stack", "Marketing"):
            Categoria.objects.get_or_create(nome=nome)
        self.stdout.write(self.style.SUCCESS("Seed concluído."))
