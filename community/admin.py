from django.contrib import admin
from .models import (
    Group, Post, Comment, Like, ChatRoom,
    Message, Notification, Follow
)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'group_type', 'privacy', 'creator', 'member_count', 'is_active', 'created_at')
    list_filter = ('group_type', 'privacy', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('admins', 'members')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('author', 'post_type', 'title_preview', 'group', 'like_count', 'comment_count', 'is_approved', 'created_at')
    list_filter = ('post_type', 'is_approved', 'is_pinned', 'group')
    search_fields = ('title', 'content', 'author__username')
    date_hierarchy = 'created_at'
    
    def title_preview(self, obj):
        return obj.title or obj.content[:50]
    title_preview.short_description = 'Title/Content'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'content_preview', 'is_approved', 'created_at')
    list_filter = ('is_approved',)
    search_fields = ('content', 'author__username')
    
    def content_preview(self, obj):
        return obj.content[:50]
    content_preview.short_description = 'Content'


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'comment', 'created_at')
    list_filter = ('created_at',)


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_type', 'participant_count', 'is_active', 'created_at')
    list_filter = ('room_type', 'is_active')
    filter_horizontal = ('participants',)
    
    def participant_count(self, obj):
        return obj.participants.count()
    participant_count.short_description = 'Participants'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'room', 'message_type', 'content_preview', 'created_at')
    list_filter = ('message_type', 'room')
    search_fields = ('content', 'sender__username')
    
    def content_preview(self, obj):
        return obj.content[:50]
    content_preview.short_description = 'Content'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('title', 'message', 'recipient__username')


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ('follower', 'following', 'created_at')
    search_fields = ('follower__username', 'following__username')
