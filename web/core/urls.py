from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('login/', views.AccountLoginView.as_view(), name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('profile/', views.profile_view, name='profile'),
    path('logout/', LogoutView.as_view(next_page="questions:index"), name='logout'),
]
