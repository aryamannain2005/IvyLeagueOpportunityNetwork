from django.urls import path
from . import views

app_name = 'student_profile'

urlpatterns = [
    path('', views.ProfileDetailView.as_view(), name='profile_detail'),
    path('edit/', views.ProfileUpdateView.as_view(), name='profile_edit'),
    path('feed/', views.PersonalizedFeedView.as_view(), name='personalized_feed'),
    path('saved/', views.SavedOpportunitiesView.as_view(), name='saved_opportunities'),
    path('skills/', views.SkillListView.as_view(), name='skill_list'),
    path('api/save/<int:opportunity_id>/', views.save_opportunity, name='save_opportunity'),
    path('api/unsave/<int:opportunity_id>/', views.unsave_opportunity, name='unsave_opportunity'),
    path('api/add-skill/', views.add_skill, name='add_skill'),
    path('api/feed/', views.get_feed_api, name='feed_api'),
]
