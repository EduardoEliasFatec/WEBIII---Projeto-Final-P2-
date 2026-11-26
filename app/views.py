import logging
from decimal import Decimal

import requests
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Min
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import FormServico
from .models import Categoria, Pedido, Servico
from .supabase_client import get_supabase

log = logging.getLogger(__name__)


# ---------------------------------------------------------------- páginas públicas
def index(request):
    return render(request, "index.html")


def _listar_integrantes():
    """Lê os integrantes no Supabase. Retorna (lista, erro)."""
    sb = get_supabase()
    if sb is None:
        return [], "Supabase não configurado (defina SUPABASE_URL e SUPABASE_KEY)."
    try:
        resp = sb.table("integrantes").select("*").order("id").execute()
        return resp.data or [], None
    except Exception as exc:  # rede, chave inválida, tabela inexistente...
        log.exception("Erro ao consultar Supabase")
        return [], f"Não foi possível consultar o banco remoto ({exc.__class__.__name__})."


def quem_somos(request):
    integrantes, erro = _listar_integrantes()
    return render(request, "quem_somos.html", {"integrantes": integrantes, "erro": erro})


def produtos(request):
    locais = Servico.objects.filter(ativo=True).select_related("categoria")
    try:
        resp = requests.get("https://api.tvmaze.com/shows?page=0", timeout=6)
        resp.raise_for_status()
        produtos_api = resp.json()
    except Exception:
        log.warning("API externa de filmes indisponível")
        produtos_api = []
    return render(request, "produtos.html", {"servicos": locais, "produtos_api": produtos_api})


@login_required
@require_POST
def comprar(request, id_servico):
    servico = get_object_or_404(Servico, id=id_servico, ativo=True)
    Pedido.objects.create(
        usuario=request.user,
        servico=servico,
        nome=servico.nome,
        descricao=servico.descricao,
        preco=servico.preco,
        imagem=servico.imagem.url if servico.imagem else "",
    )
    messages.success(request, f"“{servico.nome}” foi adicionado aos seus pedidos.")
    return redirect("meus_pedidos")


# ---------------------------------------------------------------- área logada
@login_required
def meus_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user)
    total = sum((p.preco for p in pedidos), Decimal("0"))
    return render(request, "meus_pedidos.html", {"pedidos": pedidos, "total": total})


def _url_filtro(request, **novos):
    """Monta a query string mantendo os filtros atuais e trocando os informados."""
    params = request.GET.copy()
    for chave, valor in novos.items():
        if valor in (None, ""):
            params.pop(chave, None)
        else:
            params[chave] = valor
    qs = params.urlencode()
    return f"?{qs}" if qs else "?"


@login_required
def servicos(request):
    todos = Servico.objects.select_related("categoria")
    stats = todos.aggregate(menor=Min("preco"), maior=Max("preco"))
    ativos = todos.filter(ativo=True).count()
    lista = todos

    busca = request.GET.get("busca", "").strip()
    categoria = request.GET.get("categoria", "")
    preco = request.GET.get("preco", "")
    ordem = request.GET.get("ordem", "")

    if busca:
        lista = lista.filter(nome__icontains=busca)
    if categoria.isdigit():
        lista = lista.filter(categoria_id=categoria)
    if preco == "baixo":
        lista = lista.filter(preco__lte=500)
    elif preco == "medio":
        lista = lista.filter(preco__gt=500, preco__lte=1500)
    elif preco == "alto":
        lista = lista.filter(preco__gt=1500)
    lista = lista.order_by({"menor": "preco", "maior": "-preco"}.get(ordem, "nome"))

    ctx = {
        "servicos": lista,
        "total": todos.count(),
        "menor": stats["menor"],
        "maior": stats["maior"],
        "ativos": ativos,
        "inativos": todos.count() - ativos,
        "busca": busca,
        "filtros_categoria": [
            {"nome": c.nome, "ativo": categoria == str(c.id), "url": _url_filtro(request, categoria=c.id)}
            for c in Categoria.objects.filter(ativo=True)
        ],
        "filtros_preco": [
            {"nome": n, "ativo": preco == v, "url": _url_filtro(request, preco=v)}
            for v, n in (("baixo", "Até R$ 500"), ("medio", "R$ 500 – R$ 1.500"), ("alto", "Acima de R$ 1.500"))
        ],
        "filtros_ordem": [
            {"nome": n, "ativo": ordem == v, "url": _url_filtro(request, ordem=v)}
            for v, n in (("menor", "Menor preço"), ("maior", "Maior preço"), ("nome", "Nome"))
        ],
        "limpar": request.GET.keys() and "?" or None,
    }
    return render(request, "servicos.html", ctx)


@login_required
def add_servico(request):
    form = FormServico(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Serviço cadastrado.")
        return redirect("servicos")
    return render(request, "form_servico.html", {"form": form, "editando": False})


@login_required
def edit_servico(request, id_servico):
    servico = get_object_or_404(Servico, id=id_servico)
    form = FormServico(request.POST or None, request.FILES or None, instance=servico)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Serviço atualizado.")
        return redirect("servicos")
    return render(request, "form_servico.html", {"form": form, "editando": True, "servico": servico})


@login_required
@require_POST
def del_servico(request, id_servico):
    get_object_or_404(Servico, id=id_servico).delete()
    messages.success(request, "Serviço excluído.")
    return redirect("servicos")


@login_required
def relatorios(request):
    todos = Servico.objects.all()
    ativos = todos.filter(ativo=True).count()
    inativos = todos.count() - ativos
    por_categoria = todos.values("categoria__nome").annotate(qtd=Count("id")).order_by("categoria__nome")
    return render(request, "relatorios.html", {
        "total": todos.count(),
        "ativos": ativos,
        "inativos": inativos,
        "labels": [i["categoria__nome"] or "Sem categoria" for i in por_categoria],
        "valores": [i["qtd"] for i in por_categoria],
    })


# ---------------------------------------------------------------- equipe (Supabase)
def _supabase_ou_erro(request):
    sb = get_supabase()
    if sb is None:
        messages.error(request, "Supabase não configurado (SUPABASE_URL / SUPABASE_KEY).")
    return sb


def _dados_integrante(request):
    return {
        "nome": request.POST.get("nome", "").strip(),
        "cargo": request.POST.get("cargo", "").strip(),
        "biografia": request.POST.get("biografia", "").strip(),
        "foto_url": request.POST.get("foto", "").strip(),
    }


@login_required
def equipe(request):
    integrantes, erro = _listar_integrantes()
    if erro:
        messages.error(request, erro)
    return render(request, "equipe.html", {"integrantes": integrantes})


@login_required
def add_integrante(request):
    if request.method == "POST":
        dados = _dados_integrante(request)
        if not dados["nome"]:
            messages.error(request, "Informe o nome do integrante.")
        elif (sb := _supabase_ou_erro(request)) is not None:
            try:
                sb.table("integrantes").insert(dados).execute()
                messages.success(request, "Integrante cadastrado.")
                return redirect("equipe")
            except Exception:
                log.exception("Erro ao inserir integrante")
                messages.error(request, "Erro ao salvar no banco remoto.")
        return render(request, "form_integrante.html", {"integrante": dados, "editando": False})
    return render(request, "form_integrante.html", {"integrante": {}, "editando": False})


@login_required
def edit_integrante(request, id_integrante):
    sb = _supabase_ou_erro(request)
    if sb is None:
        return redirect("equipe")
    if request.method == "POST":
        dados = _dados_integrante(request)
        try:
            sb.table("integrantes").update(dados).eq("id", id_integrante).execute()
            messages.success(request, "Integrante atualizado.")
            return redirect("equipe")
        except Exception:
            log.exception("Erro ao atualizar integrante")
            messages.error(request, "Erro ao salvar no banco remoto.")
            dados["id"] = id_integrante
            return render(request, "form_integrante.html", {"integrante": dados, "editando": True})
    try:
        resp = sb.table("integrantes").select("*").eq("id", id_integrante).execute()
        integrante = resp.data[0] if resp.data else None
    except Exception:
        log.exception("Erro ao buscar integrante")
        integrante = None
    if not integrante:
        messages.error(request, "Integrante não encontrado.")
        return redirect("equipe")
    return render(request, "form_integrante.html", {"integrante": integrante, "editando": True})


@login_required
@require_POST
def del_integrante(request, id_integrante):
    sb = _supabase_ou_erro(request)
    if sb is not None:
        try:
            sb.table("integrantes").delete().eq("id", id_integrante).execute()
            messages.success(request, "Integrante excluído.")
        except Exception:
            log.exception("Erro ao excluir integrante")
            messages.error(request, "Erro ao excluir no banco remoto.")
    return redirect("equipe")
