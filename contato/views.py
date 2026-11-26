from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ContatoForm
from .models import Contato


def novo_contato(request):  # público: não exige login
    form = ContatoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Mensagem enviada! Entraremos em contato em breve.")
        return redirect("novo_contato")
    return render(request, "novo_contato.html", {"form": form})


@login_required
def lista_contatos(request):
    contatos = Contato.objects.all()
    return render(request, "lista_contatos.html", {"contatos": contatos})


@login_required
@require_POST
def del_contato(request, id_contato):
    get_object_or_404(Contato, id=id_contato).delete()
    messages.success(request, "Contato excluído.")
    return redirect("lista_contatos")
