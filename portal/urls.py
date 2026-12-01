from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='portal/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('after-login/', views.after_login, name='after_login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('approver/', views.approver_dashboard, name='approver_dashboard'),
    path('approver/application/<int:pk>/', views.application_detail, name='application_detail'),
    path('approver/application/<int:pk>/approve/', views.approve, name='approve'),
    path('approver/application/<int:pk>/reject/', views.reject, name='reject'),
    path('approver/export.xlsx', views.export_excel, name='export_excel'),
    path('approver/all-cards.pdf', views.all_cards_pdf, name='all_cards_pdf'),
    path('approver/letters/', views.letters, name='letters'),
    path('approver/letters/<int:pk>/issue/', views.letter_issue, name='letter_issue'),
    path('approver/letters/<int:pk>/preview.pdf', views.letter_preview, name='letter_preview'),
    path('letter/<int:pk>/download/', views.letter_download, name='letter_download'),
    path('card/<int:pk>/preview.pdf', views.card_preview, name='card_preview'),
    path('card/<int:pk>/download/', views.card_download, name='card_download'),
]
