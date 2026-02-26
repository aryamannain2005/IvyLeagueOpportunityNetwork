from django.urls import path
from . import views

app_name = 'opportunity_extraction'

urlpatterns = [
    path('', views.OpportunityListView.as_view(), name='opportunity_list'),
    path('<int:pk>/', views.OpportunityDetailView.as_view(), name='opportunity_detail'),
    path('universities/', views.UniversityListView.as_view(), name='university_list'),
    path('api/scrape/<int:university_id>/', views.trigger_scraping, name='trigger_scraping'),
    path('api/status/', views.scraping_status, name='scraping_status'),
]
