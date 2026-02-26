"""
URL configuration for IvyLeagueOpportunityNetwork project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', __import__('IvyLeagueOpportunityNetwork.views', fromlist=['home']).home, name='home'),
    path('accounts/', include('allauth.urls')),
    path('admin/', admin.site.urls),
    path('opportunities/', include('opportunity_extraction.urls')),
    path('classification/', include('classification.urls')),
    path('profile/', include('student_profile.urls')),
    path('applications/', include('auto_application.urls')),
    path('community/', include('community.urls')),
    path('ranking/', include('ranking_engine.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
