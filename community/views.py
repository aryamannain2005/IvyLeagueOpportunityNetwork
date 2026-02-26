from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q, Count
from django.contrib.auth.models import User
from .models import (
    Group, Post, Comment, Like, ChatRoom,
    Message, Notification, Follow
)


# ============ Group Views ============

class GroupListView(ListView):
    """View to list all public groups."""
    model = Group
    template_name = 'community/group_list.html'
    context_object_name = 'groups'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Group.objects.filter(is_active=True)
        
        # Filter by type
        group_type = self.request.GET.get('type')
        if group_type:
            queryset = queryset.filter(group_type=group_type)
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        
        # Exclude private groups for non-members
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(privacy='PUBLIC')
        
        return queryset.annotate(member_count_val=Count('members')).order_by('-member_count_val')


class GroupDetailView(DetailView):
    """View to display group details and posts."""
    model = Group
    template_name = 'community/group_detail.html'
    context_object_name = 'group'
    slug_url_kwarg = 'slug'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['posts'] = self.object.posts.filter(is_approved=True)[:20]
        context['is_member'] = (
            self.request.user.is_authenticated and
            self.object.members.filter(id=self.request.user.id).exists()
        )
        context['is_admin'] = (
            self.request.user.is_authenticated and
            self.object.admins.filter(id=self.request.user.id).exists()
        )
        return context


class GroupCreateView(LoginRequiredMixin, CreateView):
    """View to create a new group."""
    model = Group
    template_name = 'community/group_form.html'
    fields = ['name', 'slug', 'description', 'group_type', 'privacy', 'cover_image']
    
    def form_valid(self, form):
        form.instance.creator = self.request.user
        response = super().form_valid(form)
        # Add creator as admin and member
        self.object.admins.add(self.request.user)
        self.object.members.add(self.request.user)
        return response
    
    def get_success_url(self):
        return f'/community/groups/{self.object.slug}/'


# ============ Post Views ============

class PostListView(ListView):
    """View to list all posts (feed)."""
    model = Post
    template_name = 'community/post_list.html'
    context_object_name = 'posts'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Post.objects.filter(is_approved=True)
        
        # Filter by type
        post_type = self.request.GET.get('type')
        if post_type:
            queryset = queryset.filter(post_type=post_type)
        
        return queryset.select_related('author', 'group').prefetch_related('likes', 'comments')


class PostDetailView(DetailView):
    """View to display post details with comments."""
    model = Post
    template_name = 'community/post_detail.html'
    context_object_name = 'post'
    
    def get_object(self):
        obj = super().get_object()
        # Increment view count
        obj.views_count += 1
        obj.save(update_fields=['views_count'])
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comments'] = self.object.comments.filter(
            is_approved=True, parent__isnull=True
        ).select_related('author').prefetch_related('replies')
        context['user_liked'] = (
            self.request.user.is_authenticated and
            self.object.likes.filter(user=self.request.user).exists()
        )
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    """View to create a new post."""
    model = Post
    template_name = 'community/post_form.html'
    fields = ['post_type', 'title', 'content', 'image', 'link_url', 'group']
    
    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
    
    def get_success_url(self):
        return f'/community/posts/{self.object.pk}/'


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """View to update a post."""
    model = Post
    template_name = 'community/post_form.html'
    fields = ['title', 'content', 'image', 'link_url']
    
    def test_func(self):
        return self.get_object().author == self.request.user
    
    def get_success_url(self):
        return f'/community/posts/{self.object.pk}/'


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """View to delete a post."""
    model = Post
    template_name = 'community/post_confirm_delete.html'
    success_url = '/community/posts/'
    
    def test_func(self):
        return self.get_object().author == self.request.user


# ============ Chat Views ============

class ChatRoomListView(LoginRequiredMixin, ListView):
    """View to list user's chat rooms."""
    model = ChatRoom
    template_name = 'community/chat_list.html'
    context_object_name = 'chat_rooms'
    
    def get_queryset(self):
        return ChatRoom.objects.filter(
            participants=self.request.user,
            is_active=True
        ).prefetch_related('participants', 'messages')


class ChatRoomDetailView(LoginRequiredMixin, DetailView):
    """View to display chat room with messages."""
    model = ChatRoom
    template_name = 'community/chat_detail.html'
    context_object_name = 'chat_room'
    
    def get_queryset(self):
        return ChatRoom.objects.filter(participants=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['messages'] = self.object.messages.select_related('sender')[:100]
        context['display_name'] = self.object.get_display_name(self.request.user)
        return context


# ============ API Endpoints ============

@login_required
@require_POST
def join_group(request, group_id):
    """API endpoint to join a group."""
    group = get_object_or_404(Group, id=group_id)
    
    if group.privacy == 'INVITE_ONLY':
        return JsonResponse({'error': 'This group is invite only'}, status=403)
    
    group.members.add(request.user)
    
    return JsonResponse({
        'status': 'success',
        'group_id': group_id,
        'member_count': group.member_count()
    })


@login_required
@require_POST
def leave_group(request, group_id):
    """API endpoint to leave a group."""
    group = get_object_or_404(Group, id=group_id)
    group.members.remove(request.user)
    
    return JsonResponse({
        'status': 'success',
        'group_id': group_id
    })


@login_required
@require_POST
def like_post(request, post_id):
    """API endpoint to like/unlike a post."""
    post = get_object_or_404(Post, id=post_id)
    
    like, created = Like.objects.get_or_create(
        user=request.user,
        post=post
    )
    
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
        # Create notification
        if post.author != request.user:
            Notification.objects.create(
                recipient=post.author,
                sender=request.user,
                notification_type='LIKE',
                title=f'{request.user.username} liked your post',
                related_post=post
            )
    
    return JsonResponse({
        'status': 'success',
        'liked': liked,
        'like_count': post.like_count()
    })


@login_required
@require_POST
def add_comment(request, post_id):
    """API endpoint to add a comment."""
    post = get_object_or_404(Post, id=post_id)
    content = request.POST.get('content')
    parent_id = request.POST.get('parent_id')
    
    if not content:
        return JsonResponse({'error': 'Content is required'}, status=400)
    
    parent = None
    if parent_id:
        parent = get_object_or_404(Comment, id=parent_id)
    
    comment = Comment.objects.create(
        post=post,
        author=request.user,
        parent=parent,
        content=content
    )
    
    # Create notification
    if post.author != request.user:
        Notification.objects.create(
            recipient=post.author,
            sender=request.user,
            notification_type='COMMENT',
            title=f'{request.user.username} commented on your post',
            related_post=post,
            related_comment=comment
        )
    
    return JsonResponse({
        'status': 'success',
        'comment_id': comment.id,
        'content': comment.content,
        'author': comment.author.username,
        'created_at': comment.created_at.isoformat()
    })


@login_required
@require_POST
def send_message(request, room_id):
    """API endpoint to send a chat message."""
    room = get_object_or_404(ChatRoom, id=room_id, participants=request.user)
    content = request.POST.get('content')
    
    if not content:
        return JsonResponse({'error': 'Content is required'}, status=400)
    
    message = Message.objects.create(
        room=room,
        sender=request.user,
        content=content
    )
    
    # Update room timestamp
    room.save()  # This updates updated_at
    
    # Create notifications for other participants
    for participant in room.participants.exclude(id=request.user.id):
        Notification.objects.create(
            recipient=participant,
            sender=request.user,
            notification_type='MESSAGE',
            title=f'New message from {request.user.username}',
            message=content[:100]
        )
    
    return JsonResponse({
        'status': 'success',
        'message_id': message.id,
        'content': message.content,
        'created_at': message.created_at.isoformat()
    })


@login_required
@require_POST
def follow_user(request, user_id):
    """API endpoint to follow/unfollow a user."""
    target_user = get_object_or_404(User, id=user_id)
    
    if target_user == request.user:
        return JsonResponse({'error': 'Cannot follow yourself'}, status=400)
    
    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=target_user
    )
    
    if not created:
        follow.delete()
        following = False
    else:
        following = True
        Notification.objects.create(
            recipient=target_user,
            sender=request.user,
            notification_type='FOLLOW',
            title=f'{request.user.username} started following you'
        )
    
    return JsonResponse({
        'status': 'success',
        'following': following,
        'follower_count': target_user.followers.count()
    })


@login_required
def get_notifications(request):
    """API endpoint to get user notifications."""
    notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')[:20]
    
    return JsonResponse({
        'notifications': [
            {
                'id': n.id,
                'type': n.notification_type,
                'title': n.title,
                'message': n.message,
                'is_read': n.is_read,
                'created_at': n.created_at.isoformat(),
            }
            for n in notifications
        ],
        'unread_count': Notification.objects.filter(
            recipient=request.user, is_read=False
        ).count()
    })


@login_required
@require_POST
def mark_notifications_read(request):
    """API endpoint to mark notifications as read."""
    notification_ids = request.POST.getlist('ids')
    
    if notification_ids:
        Notification.objects.filter(
            recipient=request.user,
            id__in=notification_ids
        ).update(is_read=True)
    else:
        # Mark all as read
        Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).update(is_read=True)
    
    return JsonResponse({'status': 'success'})
