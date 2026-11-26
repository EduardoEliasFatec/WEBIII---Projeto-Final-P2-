from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from contato.models import Contato
from login.models import Perfil

from .models import Categoria, Pedido, Servico


class FakeQuery:
    def __init__(self, db):
        self.db, self.op, self.payload, self.filt = db, "select", None, None

    def select(self, *a): return self
    def order(self, *a, **k): return self
    def insert(self, d): self.op, self.payload = "insert", d; return self
    def update(self, d): self.op, self.payload = "update", d; return self
    def delete(self): self.op = "delete"; return self
    def eq(self, col, val): self.filt = (col, val); return self

    def execute(self):
        class R: pass
        r = R()
        rows = self.db["rows"]
        match = lambda x: self.filt is None or str(x[self.filt[0]]) == str(self.filt[1])
        if self.op == "insert":
            rows.append({"id": len(rows) + 1, "foto_url": "", **self.payload})
        elif self.op == "update":
            [x.update(self.payload) for x in rows if match(x)]
        elif self.op == "delete":
            self.db["rows"] = [x for x in rows if not match(x)]
        r.data = [x for x in self.db["rows"] if match(x)]
        return r


class FakeSupabase:
    def __init__(self): self.db = {"rows": [{"id": 1, "nome": "Mariana", "cargo": "QA", "biografia": "Qualidade", "foto_url": "http://x/y.png"}]}
    def table(self, name): return FakeQuery(self.db)


class ProjetoTests(TestCase):
    def setUp(self):
        self.sb = FakeSupabase()
        p = patch("app.views.get_supabase", return_value=self.sb); p.start(); self.addCleanup(p.stop)
        self.cat = Categoria.objects.create(nome="Design")
        self.s = Servico.objects.create(nome="Logo", descricao="Identidade", preco=Decimal("1500"), categoria=self.cat)
        self.cliente = User.objects.create_user("ana", "ana@x.com", "Senha-forte-123")
        self.admin = User.objects.create_superuser("admin", "a@x.com", "Senha-forte-123")

    # públicas
    def test_paginas_publicas(self):
        for n in ("index", "quem_somos", "produtos", "novo_contato", "login", "cadastro", "password_reset"):
            with patch("app.views.requests.get", side_effect=Exception("offline")):
                self.assertEqual(self.client.get(reverse(n)).status_code, 200, n)

    def test_quem_somos_le_supabase(self):
        self.assertContains(self.client.get(reverse("quem_somos")), "Mariana")

    def test_contato_sem_login(self):
        r = self.client.post(reverse("novo_contato"), {"nome": "F", "email": "f@x.com", "telefone": "1", "mensagem": "oi"})
        self.assertRedirects(r, reverse("novo_contato"))
        self.assertEqual(Contato.objects.count(), 1)

    # acesso
    def test_rotas_protegidas(self):
        for n in ("dashboard", "perfil", "servicos", "add_servico", "equipe", "add_integrante", "relatorios", "meus_pedidos", "lista_contatos"):
            r = self.client.get(reverse(n))
            self.assertEqual(r.status_code, 302, n)
            self.assertIn("/login/", r.url)

    def test_comprar_exige_login_e_post(self):
        r = self.client.post(reverse("comprar", args=[self.s.id]))
        self.assertEqual(r.status_code, 302); self.assertEqual(Pedido.objects.count(), 0)
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(reverse("comprar", args=[self.s.id])).status_code, 405)
        self.client.post(reverse("comprar", args=[self.s.id]))
        self.assertEqual(Pedido.objects.filter(usuario=self.cliente).count(), 1)
        self.assertContains(self.client.get(reverse("meus_pedidos")), "1500,00")

    def test_pedidos_so_do_proprio_usuario(self):
        Pedido.objects.create(usuario=self.admin, nome="Segredo", preco=1)
        self.client.force_login(self.cliente)
        self.assertNotContains(self.client.get(reverse("meus_pedidos")), "Segredo")

    # login / cadastro / redirecionamento
    def test_cadastro_cria_perfil_cliente(self):
        r = self.client.post(reverse("cadastro"), {"username": "novo", "email": "n@x.com", "password1": "Senha-forte-123", "password2": "Senha-forte-123"})
        self.assertRedirects(r, reverse("login"))
        self.assertEqual(Perfil.objects.get(usuario__username="novo").tipo_usuario, "cliente")

    def test_login_cliente_vai_ao_dashboard(self):
        r = self.client.post(reverse("login"), {"username": "ana", "password": "Senha-forte-123"})
        self.assertRedirects(r, "/login/dashboard/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/login/dashboard/"), "Olá, ana")

    def test_login_admin_vai_ao_painel_admin(self):
        r = self.client.post(reverse("login"), {"username": "admin", "password": "Senha-forte-123"})
        self.assertRedirects(r, "/admin/", fetch_redirect_response=False)

    def test_perfil_administrador_ganha_acesso_admin(self):
        p = self.cliente.perfil; p.tipo_usuario = "administrador"; p.save()
        self.cliente.refresh_from_db(); self.assertTrue(self.cliente.is_staff)

    def test_editar_perfil_e_senha(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("perfil"), {"first_name": "Ana", "last_name": "Lima", "email": "novo@x.com"})
        self.cliente.refresh_from_db(); self.assertEqual(self.cliente.last_name, "Lima")
        r = self.client.post(reverse("alterar-senha"), {"old_password": "Senha-forte-123", "new_password1": "Outra-senha-987", "new_password2": "Outra-senha-987"})
        self.assertEqual(r.status_code, 302)

    def test_recuperacao_de_senha_envia_email(self):
        self.client.post(reverse("password_reset"), {"email": "ana@x.com"})
        self.assertEqual(len(mail.outbox), 1)

    # CRUD serviços
    def test_crud_servico_e_filtros(self):
        self.client.force_login(self.cliente)
        r = self.client.post(reverse("add_servico"), {"nome": "Site", "descricao": "d", "preco": "2000", "categoria": self.cat.id, "ativo": "on"})
        self.assertRedirects(r, reverse("servicos"))
        novo = Servico.objects.get(nome="Site")
        self.client.post(reverse("edit_servico", args=[novo.id]), {"nome": "Site 2", "descricao": "d", "preco": "2100", "ativo": "on"})
        novo.refresh_from_db(); self.assertEqual(novo.nome, "Site 2")
        for qs in ("?busca=Logo", "?preco=baixo", "?preco=medio", "?preco=alto", "?ordem=maior", f"?categoria={self.cat.id}"):
            self.assertEqual(self.client.get(reverse("servicos") + qs).status_code, 200, qs)
        self.assertContains(self.client.get(reverse("servicos") + "?busca=Logo"), "Logo")
        self.assertEqual(self.client.get(reverse("del_servico", args=[novo.id])).status_code, 405)
        self.client.post(reverse("del_servico", args=[novo.id]))
        self.assertFalse(Servico.objects.filter(id=novo.id).exists())

    def test_excluir_servico_preserva_pedido(self):
        Pedido.objects.create(usuario=self.cliente, servico=self.s, nome="Logo", preco=1500)
        self.client.force_login(self.cliente)
        self.client.post(reverse("del_servico", args=[self.s.id]))
        self.assertEqual(Pedido.objects.count(), 1)

    # equipe (Supabase)
    def test_crud_equipe(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("add_integrante"), {"nome": "Felipe", "cargo": "Dev", "biografia": "b", "foto": ""})
        self.assertEqual(len(self.sb.db["rows"]), 2)
        self.assertContains(self.client.get(reverse("equipe")), "Felipe")
        self.client.post(reverse("edit_integrante", args=[2]), {"nome": "Felipe S", "cargo": "Dev", "biografia": "b", "foto": ""})
        self.assertEqual(self.sb.db["rows"][1]["nome"], "Felipe S")
        self.assertContains(self.client.get(reverse("edit_integrante", args=[2])), "Felipe S")
        self.client.post(reverse("del_integrante", args=[2]))
        self.assertEqual(len(self.sb.db["rows"]), 1)

    def test_equipe_sem_supabase_nao_quebra(self):
        self.client.force_login(self.cliente)
        with patch("app.views.get_supabase", return_value=None):
            self.assertEqual(self.client.get(reverse("equipe")).status_code, 200)
            self.assertEqual(self.client.get(reverse("quem_somos")).status_code, 200)

    # contatos / relatórios
    def test_lista_e_exclui_contato(self):
        c = Contato.objects.create(nome="F", email="f@x.com", mensagem="oi")
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("lista_contatos")), "oi")
        self.client.post(reverse("del_contato", args=[c.id]))
        self.assertEqual(Contato.objects.count(), 0)

    def test_relatorios(self):
        self.client.force_login(self.cliente)
        r = self.client.get(reverse("relatorios"))
        self.assertEqual(r.context["labels"], ["Design"]); self.assertEqual(r.context["valores"], [1])
