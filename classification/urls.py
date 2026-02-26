from django.urls import path
from . import views

app_name = 'classification'

urlpatterns = [
    path('categories/', views.CategoryListView.as_view(), name='category_list'),
    path('categories/<slug:slug>/', views.CategoryDetailView.as_view(), name='category_detail'),
    path('domains/', views.DomainAreaListView.as_view(), name='domain_list'),
    path('results/', views.ClassificationResultListView.as_view(), name='classification_list'),
    path('api/classify/<int:opportunity_id>/', views.classify_opportunity, name='classify_opportunity'),
    path('api/classify-all/', views.classify_all, name='classify_all'),
    path('api/verify/<int:classification_id>/', views.verify_classification, name='verify_classification'),
    path('api/stats/', views.classification_stats, name='classification_stats'),
]
