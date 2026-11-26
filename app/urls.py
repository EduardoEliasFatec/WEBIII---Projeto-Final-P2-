from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("quem-somos/", views.quem_somos, name="quem_somos"),
    path("produtos/", views.produtos, name="produtos"),
    path("comprar/<int:id_servico>/", views.comprar, name="comprar"),
    path("meus-pedidos/", views.meus_pedidos, name="meus_pedidos"),
    path("servicos/", views.servicos, name="servicos"),
    path("servicos/novo/", views.add_servico, name="add_servico"),
    path("servicos/<int:id_servico>/editar/", views.edit_servico, name="edit_servico"),
    path("servicos/<int:id_servico>/excluir/", views.del_servico, name="del_servico"),
    path("equipe/", views.equipe, name="equipe"),
    path("equipe/novo/", views.add_integrante, name="add_integrante"),
    path("equipe/<str:id_integrante>/editar/", views.edit_integrante, name="edit_integrante"),
    path("equipe/<str:id_integrante>/excluir/", views.del_integrante, name="del_integrante"),
    path("relatorios/", views.relatorios, name="relatorios"),
]
