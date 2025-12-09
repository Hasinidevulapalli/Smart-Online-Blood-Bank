"""onlinebloodbank URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from home import views

urlpatterns = [
    path('users/', views.users, name="users"),
    path('donars/', views.donars, name="donars"),
    #path('',views.home, name="home"),
    path('',views.html, name="html"),
    path('login',views.login, name="login"),
    path('verify', views.verify, name='verify'),
    path('signup',views.signup, name="signup"),
    path('dashboard',views.dashboard, name="dashboard"),
    path('bloodstock/', views.bloodstock, name='bloodstock'),

    path("add_donor/", views.add_donor, name="add_donor"),
    path("donors/", views.list_donors, name="list_donors"),
    path("add1/", views.add1, name="add1"),
    path("add_recipient", views.add_recipient, name="add_recipient"),
    path("recipients/", views.list_recipients, name="list_recipients"),
    path("add2/", views.add2, name="add2"),
    path("add_inventory", views.add_inventory, name="add_inventory"),
    path("add3/", views.add3, name="add3"),
    path("history/", views.history, name="history"),
    #path("donor-list/", views.donor_list, name="donor_list"),
]




