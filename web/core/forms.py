from pathlib import Path

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Profile


class AvatarField(forms.ImageField):
    def to_python(self, data):
        if getattr(data, "size", 0) > 2 * 1024 * 1024:
            raise forms.ValidationError("Аватар должен быть не больше 2 МиБ.")

        upload = super().to_python(data)
        if upload is not None:
            formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
            expected = formats.get(Path(upload.name).suffix.lower())
            if expected != upload.image.format:
                raise forms.ValidationError("Выберите изображение JPEG или PNG с соответствующим расширением.")
        return upload

    def widget_attrs(self, widget):
        attrs = super().widget_attrs(widget)
        attrs["accept"] = "image/jpeg,image/png"
        return attrs


class SignupForm(UserCreationForm):
    first_name = forms.CharField(label="Имя", max_length=150)
    email = forms.EmailField(label="Электронная почта", max_length=254)
    avatar = AvatarField(label="Аватар", required=False)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        labels = {"username": "Логин"}
        fields = (
            "username",
            "first_name",
            "email",
            "password1",
            "password2",
            "avatar",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.help_text = ""
            field.widget.attrs["class"] = "visually-hidden" if name == "avatar" else "settings-input"

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)

        if commit:
            Profile.objects.create(
                user=user,
                avatar=self.cleaned_data.get("avatar"),
            )

        return user


class ProfileEditForm(forms.ModelForm):
    email = forms.EmailField(
        label="Электронная почта",
        max_length=254,
        widget=forms.EmailInput(attrs={"class": "settings-input"}),
    )
    first_name = forms.CharField(
        label="Имя",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "settings-input"}),
    )
    avatar = AvatarField(label="Новый аватар", required=False)

    class Meta:
        model = get_user_model()
        fields = ("email", "first_name", "avatar")

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)

        if commit:
            user.save(update_fields=["email", "first_name"])

            profile, _ = Profile.objects.get_or_create(user=user)
            avatar = self.cleaned_data["avatar"]
            if avatar:
                profile.avatar = avatar
                profile.save(update_fields=["avatar"])

        return user
