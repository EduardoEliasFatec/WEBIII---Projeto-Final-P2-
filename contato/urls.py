from django.urls import path

from . import views

urlpatterns = [
    path("contato/", views.novo_contato, name="novo_contato"),
    path("contatos/", views.lista_contatos, name="lista_contatos"),
    path("contatos/<int:id_contato>/excluir/", views.del_contato, name="del_contato"),
]
