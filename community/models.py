from django.db import models
from django.contrib.auth.models import User
from student_profile.models import StudentProfile


class Group(models.Model):
    """Model representing a community group."""
    
    GROUP_TYPES = [
        ('ACADEMIC', 'Academic'),
        ('RESEARCH', 'Research'),
        ('CAREER', 'Career'),
        ('SOCIAL', 'Social'),
        ('UNIVERSITY', 'University-specific'),
        ('FIELD', 'Field of Study'),
    ]
    
    PRIVACY_CHOICES = [
        ('PUBLIC', 'Public'),
        ('PRIVATE', 'Private'),
        ('INVITE_ONLY', 'Invite Only'),
    ]
    
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    group_type = models.CharField(max_length=20, choices=GROUP_TYPES, default='ACADEMIC')
    privacy = models.CharField(max_length=20, choices=PRIVACY_CHOICES, default='PUBLIC')
    
    # Group image
    cover_image = models.ImageField(upload_to='group_covers/', blank=True)
    icon = models.ImageField(upload_to='group_icons/', blank=True)
    
    # Membership
    creator = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='created_groups'
    )
    admins = models.ManyToManyField(User, blank=True, related_name='admin_groups')
    members = models.ManyToManyField(User, blank=True, related_name='joined_groups')
    
    # Settings
    allow_member_posts = models.BooleanField(default=True)
    require_post_approval = models.BooleanField(default=False)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def member_count(self):
        return self.members.count()


class Post(models.Model):
    """Model representing a community post."""
    
    POST_TYPES = [
        ('TEXT', 'Text Post'),
        ('LINK', 'Link'),
        ('IMAGE', 'Image'),
        ('POLL', 'Poll'),
        ('QUESTION', 'Question'),
        ('OPPORTUNITY', 'Opportunity Share'),
    ]
    
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    group = models.ForeignKey(
        Group, on_delete=models.CASCADE, null=True, blank=True, related_name='posts'
    )
    
    post_type = models.CharField(max_length=20, choices=POST_TYPES, default='TEXT')
    title = models.CharField(max_length=300, blank=True)
    content = models.TextField()
    
    # Media
    image = models.ImageField(upload_to='post_images/', blank=True)
    link_url = models.URLField(blank=True)
    
    # Related opportunity (for opportunity shares)
    related_opportunity = models.ForeignKey(
        'opportunity_extraction.Opportunity',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='shared_posts'
    )
    
    # Engagement metrics
    views_count = models.PositiveIntegerField(default=0)
    
    # Moderation
    is_approved = models.BooleanField(default=True)
    is_pinned = models.BooleanField(default=False)
    is_locked = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_pinned', '-created_at']
    
    def __str__(self):
        return f"{self.author.username}: {self.title or self.content[:50]}"
    
    def like_count(self):
        return self.likes.count()
    
    def comment_count(self):
        return self.comments.count()


class Comment(models.Model):
    """Model representing a comment on a post."""
    
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies'
    )
    
    content = models.TextField(max_length=2000)
    
    # Moderation
    is_approved = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.author.username} on {self.post}: {self.content[:30]}"
    
    def like_count(self):
        return self.likes.count()


class Like(models.Model):
    """Model representing a like on a post or comment."""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, null=True, blank=True, related_name='likes'
    )
    comment = models.ForeignKey(
        Comment, on_delete=models.CASCADE, null=True, blank=True, related_name='likes'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [
            ['user', 'post'],
            ['user', 'comment'],
        ]
    
    def __str__(self):
        target = self.post or self.comment
        return f"{self.user.username} likes {target}"


class ChatRoom(models.Model):
    """Model representing a chat room."""
    
    ROOM_TYPES = [
        ('DIRECT', 'Direct Message'),
        ('GROUP', 'Group Chat'),
    ]
    
    name = models.CharField(max_length=200, blank=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, default='DIRECT')
    participants = models.ManyToManyField(User, related_name='chat_rooms')
    
    # For group chats linked to community groups
    linked_group = models.OneToOneField(
        Group, on_delete=models.CASCADE, null=True, blank=True, related_name='chat_room'
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        if self.name:
            return self.name
        participants = self.participants.all()[:3]
        return ', '.join([p.username for p in participants])
    
    def get_display_name(self, for_user):
        """Get display name for a specific user."""
        if self.name:
            return self.name
        other_participants = self.participants.exclude(id=for_user.id)
        return ', '.join([p.get_full_name() or p.username for p in other_participants[:3]])


class Message(models.Model):
    """Model representing a chat message."""
    
    MESSAGE_TYPES = [
        ('TEXT', 'Text'),
        ('IMAGE', 'Image'),
        ('FILE', 'File'),
        ('SYSTEM', 'System Message'),
    ]
    
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='TEXT')
    content = models.TextField()
    
    # Media
    attachment = models.FileField(upload_to='chat_attachments/', blank=True)
    
    # Read tracking
    read_by = models.ManyToManyField(User, blank=True, related_name='read_messages')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.sender.username}: {self.content[:30]}"


class Notification(models.Model):
    """Model representing user notifications."""
    
    NOTIFICATION_TYPES = [
        ('LIKE', 'Like'),
        ('COMMENT', 'Comment'),
        ('REPLY', 'Reply'),
        ('MENTION', 'Mention'),
        ('FOLLOW', 'Follow'),
        ('GROUP_INVITE', 'Group Invite'),
        ('MESSAGE', 'New Message'),
        ('OPPORTUNITY', 'New Opportunity'),
    ]
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True, related_name='sent_notifications'
    )
    
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    link = models.URLField(blank=True)
    
    # Related objects
    related_post = models.ForeignKey(
        Post, on_delete=models.CASCADE, null=True, blank=True
    )
    related_comment = models.ForeignKey(
        Comment, on_delete=models.CASCADE, null=True, blank=True
    )
    related_group = models.ForeignKey(
        Group, on_delete=models.CASCADE, null=True, blank=True
    )
    
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.notification_type} for {self.recipient.username}"


class Follow(models.Model):
    """Model representing user follows."""
    
    follower = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='following'
    )
    following = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='followers'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']
    
    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"
