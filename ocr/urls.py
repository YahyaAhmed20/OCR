# ocr/urls.py
from django.urls import path
from . import views

app_name = 'ocr'


urlpatterns = [
    path('', views.upload_card, name='ocr'),
    path('status/<int:card_id>/', views.card_status, name='card_status'),
    
]