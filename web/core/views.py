from urllib.parse import urlsplit

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import ProfileEditForm, SignupForm


class AccountLoginView(LoginView):
    template_name = "core/login.html"
    redirect_authenticated_user = True

    def get_redirect_url(self, request=None):
        next_url = super().get_redirect_url(request)
        if urlsplit(next_url).path == self.request.path:
            return ""
        return next_url


def signup_view(request):
    if request.method == "POST":
        form = SignupForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect("questions:index")
    else:
        form = SignupForm()

    return render(request, "core/register.html", {"form": form})


@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileEditForm(
            request.POST,
            request.FILES,
            instance=request.user,
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Настройки сохранены.")
            return redirect("core:profile")

        request.user.refresh_from_db(fields=["email", "first_name"])
    else:
        form = ProfileEditForm(instance=request.user)

    return render(request, "core/settings.html", {"form": form})
