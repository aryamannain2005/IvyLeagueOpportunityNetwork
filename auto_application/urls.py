from django.urls import path
from . import views

app_name = 'auto_application'

urlpatterns = [
    path('', views.ApplicationListView.as_view(), name='application_list'),
    path('<int:pk>/', views.ApplicationDetailView.as_view(), name='application_detail'),
    path('create/<int:opportunity_id>/', views.ApplicationCreateView.as_view(), name='application_create'),
    path('<int:pk>/edit/', views.ApplicationUpdateView.as_view(), name='application_update'),
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('templates/', views.FormTemplateListView.as_view(), name='template_list'),
    path('api/detect-form/', views.detect_form, name='detect_form'),
    path('api/save-template/', views.save_form_template, name='save_template'),
    path('api/autofill/<int:application_id>/', views.get_autofill_data, name='get_autofill'),
    path('api/submit/<int:application_id>/', views.submit_application, name='submit_application'),
]
