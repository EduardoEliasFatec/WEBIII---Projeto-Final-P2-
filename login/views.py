from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import CadastroForm, PerfilForm
from .models import Perfil


def eh_administrador(user):
    if user.is_superuser:
        return True
    perfil, _ = Perfil.objects.get_or_create(usuario=user)
    return perfil.tipo_usuario == "administrador"


class EntrarView(LoginView):
    template_name = "login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        url = self.get_redirect_url()
        if url:
            return url
        return "/admin/" if eh_administrador(self.request.user) else "/login/dashboard/"


@login_required
def dashboard(request):
    if eh_administrador(request.user):
        return redirect("/admin/")
    return render(request, "dashboard.html")


@login_required
def perfil(request):
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Dados atualizados.")
        return redirect("perfil")
    return render(request, "perfil.html", {"form": form})


def cadastro(request):
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()  # o Perfil (cliente) é criado pelo signal
        messages.success(request, "Conta criada! Faça login para continuar.")
        return redirect("login")
    return render(request, "cadastro.html", {"form": form})
