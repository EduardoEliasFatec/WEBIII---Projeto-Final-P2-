from django.contrib import admin

from .models import Categoria, Pedido, Servico


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nome", "ativo"]


@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ["nome", "preco", "categoria", "ativo"]
    list_filter = ["categoria", "ativo"]
    search_fields = ["nome", "descricao"]
    list_per_page = 25


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ["nome", "usuario", "preco", "criado_em"]
    list_filter = ["usuario"]
