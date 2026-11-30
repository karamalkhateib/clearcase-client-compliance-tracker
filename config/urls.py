from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from clients import views
from clients.forms import StaffAuthenticationForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', LoginView.as_view(authentication_form=StaffAuthenticationForm), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('', views.client_list, name='client_list'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('clients/<uuid:pk>/compliance/', views.compliance, name='compliance'),
    path('clients/new/', views.client_create, name='client_create'),
    path('clients/<uuid:pk>/', views.client_detail, name='client_detail'),
    path('clients/<uuid:pk>/edit/', views.client_edit, name='client_edit'),
]
