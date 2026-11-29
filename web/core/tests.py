from io import BytesIO

from django.contrib.auth import SESSION_KEY, get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Profile


def avatar_file(name="photo.PNG", image_format="PNG"):
    content = BytesIO()
    Image.new("RGB", (2, 2)).save(content, format=image_format)
    return SimpleUploadedFile(name, content.getvalue())


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("anna", password="maple!raven9-moon")

    def test_login_preserves_next_after_invalid_password(self):
        url = reverse("core:login")
        data = {"username": self.user.username, "password": "wrong", "next": "/hot/?page=2"}
        response = self.client.post(url, data)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertContains(response, 'value="/hot/?page=2"')
        self.assertNotIn(SESSION_KEY, self.client.session)
        data["password"] = "maple!raven9-moon"
        self.assertRedirects(self.client.post(url, data), data["next"], fetch_redirect_response=False)

    def test_login_rejects_external_next_and_login_loops(self):
        url = reverse("core:login")
        data = {"username": self.user.username, "password": "maple!raven9-moon"}
        self.assertRedirects(self.client.post(url, {**data, "next": "https://example.org/"}), "/")
        self.assertRedirects(self.client.get(url, {"next": url + "?page=1"}), "/")

    def test_logout_requires_post_and_csrf_and_returns_to_same_page(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        page = "/hot/?page=2"
        response = client.get(page)
        self.assertContains(response, 'name="next" value="/hot/?page=2"')
        url = reverse("core:logout")
        self.assertEqual(client.get(url).status_code, 405)
        self.assertEqual(client.post(url, {"next": page}).status_code, 403)
        token = client.cookies["csrftoken"].value
        self.assertRedirects(client.post(url, {"next": page, "csrfmiddlewaretoken": token}), page)
        self.assertNotIn(SESSION_KEY, client.session)

    def test_logout_rejects_external_next(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("core:logout"), {"next": "https://example.org/"})
        self.assertRedirects(response, reverse("questions:index"))


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class ProfileTests(TestCase):
    def test_signup_with_avatar_then_edit_without_replacing_it(self):
        password = "forest!cat92-apricot"
        response = self.client.post(reverse("core:signup"), {
            "username": "anna",
            "first_name": "Анна",
            "email": "anna@example.org",
            "password1": password,
            "password2": password,
            "avatar": avatar_file(),
        })
        self.assertRedirects(response, reverse("questions:index"))
        user = get_user_model().objects.get(username="anna")
        original_name = user.profile.avatar.name
        self.assertRegex(original_name, r"^avatars/[0-9a-f]{32}\.png$")
        self.assertTrue(user.profile.avatar.storage.exists(original_name))
        self.assertTrue(self.client.login(username="anna", password=password))
        url = reverse("core:profile")
        self.assertContains(self.client.get(url), original_name)
        response = self.client.post(url, {"first_name": "Аня", "email": "new@example.org"})
        self.assertRedirects(response, url)
        user.refresh_from_db()
        self.assertEqual((user.first_name, user.email), ("Аня", "new@example.org"))
        self.assertEqual(user.profile.avatar.name, original_name)

    def test_guest_and_account_without_profile(self):
        url = reverse("core:profile")
        self.assertRedirects(self.client.get(url), reverse("core:login") + "?next=/profile/")
        user = get_user_model().objects.create_user("boris")
        self.client.force_login(user)
        self.assertContains(self.client.get(url), "defualt-av.png")
        response = self.client.post(url, {"first_name": "Борис", "email": "boris@example.org"})
        self.assertRedirects(response, url)
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_invalid_avatar_preserves_profile(self):
        user = get_user_model().objects.create_user("anna", first_name="Анна")
        profile = Profile.objects.create(user=user, avatar=avatar_file())
        old_avatar = profile.avatar.name
        self.client.force_login(user)
        for upload in (
            avatar_file("photo.gif", "GIF"),
            avatar_file("photo.jpg", "PNG"),
            SimpleUploadedFile("large.png", bytes(2 * 1024 * 1024 + 1)),
        ):
            with self.subTest(name=upload.name):
                response = self.client.post(reverse("core:profile"), {
                    "first_name": "Другое имя", "email": "changed@example.org", "avatar": upload,
                })
                self.assertIn("avatar", response.context["form"].errors)
                user.refresh_from_db()
                self.assertEqual(user.first_name, "Анна")
                self.assertEqual(user.profile.avatar.name, old_avatar)
