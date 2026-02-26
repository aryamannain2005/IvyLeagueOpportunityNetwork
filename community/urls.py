from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    # Groups
    path('groups/', views.GroupListView.as_view(), name='group_list'),
    path('groups/create/', views.GroupCreateView.as_view(), name='group_create'),
    path('groups/<slug:slug>/', views.GroupDetailView.as_view(), name='group_detail'),
    
    # Posts
    path('posts/', views.PostListView.as_view(), name='post_list'),
    path('posts/create/', views.PostCreateView.as_view(), name='post_create'),
    path('posts/<int:pk>/', views.PostDetailView.as_view(), name='post_detail'),
    path('posts/<int:pk>/edit/', views.PostUpdateView.as_view(), name='post_update'),
    path('posts/<int:pk>/delete/', views.PostDeleteView.as_view(), name='post_delete'),
    
    # Chat
    path('chat/', views.ChatRoomListView.as_view(), name='chat_list'),
    path('chat/<int:pk>/', views.ChatRoomDetailView.as_view(), name='chat_detail'),
    
    # API endpoints
    path('api/groups/<int:group_id>/join/', views.join_group, name='join_group'),
    path('api/groups/<int:group_id>/leave/', views.leave_group, name='leave_group'),
    path('api/posts/<int:post_id>/like/', views.like_post, name='like_post'),
    path('api/posts/<int:post_id>/comment/', views.add_comment, name='add_comment'),
    path('api/chat/<int:room_id>/send/', views.send_message, name='send_message'),
    path('api/users/<int:user_id>/follow/', views.follow_user, name='follow_user'),
    path('api/notifications/', views.get_notifications, name='get_notifications'),
    path('api/notifications/read/', views.mark_notifications_read, name='mark_notifications_read'),
]
