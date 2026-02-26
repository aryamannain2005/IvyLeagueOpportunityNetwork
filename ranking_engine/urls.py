from django.urls import path
from . import views

app_name = 'ranking_engine'

urlpatterns = [
    # Views
    path('leaderboard/', views.LeaderboardView.as_view(), name='leaderboard'),
    path('my-score/', views.MyScoreView.as_view(), name='my_score'),
    path('score-detail/', views.ScoreDetailView.as_view(), name='score_detail'),
    path('badges/', views.BadgeListView.as_view(), name='badge_list'),
    path('badges/<slug:slug>/', views.BadgeDetailView.as_view(), name='badge_detail'),
    path('history/', views.ScoreHistoryView.as_view(), name='score_history'),
    
    # API endpoints
    path('api/calculate/', views.calculate_my_score, name='calculate_score'),
    path('api/my-rank/', views.get_my_rank, name='get_my_rank'),
    path('api/breakdown/', views.get_score_breakdown, name='get_breakdown'),
    path('api/my-badges/', views.get_my_badges, name='get_my_badges'),
    path('api/leaderboard/', views.get_leaderboard_api, name='leaderboard_api'),
    path('api/compare/<int:user_id>/', views.compare_scores, name='compare_scores'),
]
