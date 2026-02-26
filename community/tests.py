"""
Tests for the community app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import (
    Group, Post, Comment, Like, ChatRoom,
    Message, Notification, Follow
)


class GroupModelTest(TestCase):
    """Tests for the Group model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='groupcreator',
            password='testpass123'
        )
        self.group = Group.objects.create(
            name='Computer Science Students',
            slug='cs-students',
            description='A group for CS students',
            group_type='ACADEMIC',
            creator=self.user
        )
    
    def test_group_creation(self):
        """Test group is created correctly."""
        self.assertEqual(self.group.name, 'Computer Science Students')
        self.assertEqual(self.group.group_type, 'ACADEMIC')
        self.assertTrue(self.group.is_active)
    
    def test_group_str(self):
        """Test group string representation."""
        self.assertEqual(str(self.group), 'Computer Science Students')
    
    def test_member_count(self):
        """Test member count method."""
        self.assertEqual(self.group.member_count(), 0)
        self.group.members.add(self.user)
        self.assertEqual(self.group.member_count(), 1)


class PostModelTest(TestCase):
    """Tests for the Post model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='poster',
            password='testpass123'
        )
        self.post = Post.objects.create(
            author=self.user,
            post_type='TEXT',
            title='My First Post',
            content='This is the content of my first post.'
        )
    
    def test_post_creation(self):
        """Test post is created correctly."""
        self.assertEqual(self.post.author, self.user)
        self.assertEqual(self.post.title, 'My First Post')
        self.assertTrue(self.post.is_approved)
    
    def test_post_str(self):
        """Test post string representation."""
        self.assertIn('poster', str(self.post))
    
    def test_like_count(self):
        """Test like count method."""
        self.assertEqual(self.post.like_count(), 0)
        Like.objects.create(user=self.user, post=self.post)
        self.assertEqual(self.post.like_count(), 1)
    
    def test_comment_count(self):
        """Test comment count method."""
        self.assertEqual(self.post.comment_count(), 0)
        Comment.objects.create(
            post=self.post,
            author=self.user,
            content='Great post!'
        )
        self.assertEqual(self.post.comment_count(), 1)


class CommentModelTest(TestCase):
    """Tests for the Comment model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='commenter',
            password='testpass123'
        )
        self.post = Post.objects.create(
            author=self.user,
            content='A post to comment on'
        )
        self.comment = Comment.objects.create(
            post=self.post,
            author=self.user,
            content='This is a comment'
        )
    
    def test_comment_creation(self):
        """Test comment is created correctly."""
        self.assertEqual(self.comment.author, self.user)
        self.assertEqual(self.comment.post, self.post)
    
    def test_nested_comments(self):
        """Test nested/reply comments."""
        reply = Comment.objects.create(
            post=self.post,
            author=self.user,
            parent=self.comment,
            content='This is a reply'
        )
        self.assertEqual(reply.parent, self.comment)
        self.assertEqual(self.comment.replies.count(), 1)


class ChatRoomModelTest(TestCase):
    """Tests for the ChatRoom model."""
    
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='chatter1',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='chatter2',
            password='testpass123'
        )
        self.room = ChatRoom.objects.create(
            room_type='DIRECT'
        )
        self.room.participants.add(self.user1, self.user2)
    
    def test_room_creation(self):
        """Test chat room is created correctly."""
        self.assertEqual(self.room.room_type, 'DIRECT')
        self.assertEqual(self.room.participants.count(), 2)
    
    def test_get_display_name(self):
        """Test display name for user."""
        display_name = self.room.get_display_name(self.user1)
        self.assertIn('chatter2', display_name)


class FollowModelTest(TestCase):
    """Tests for the Follow model."""
    
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='follower',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='following',
            password='testpass123'
        )
    
    def test_follow_creation(self):
        """Test follow relationship is created correctly."""
        follow = Follow.objects.create(
            follower=self.user1,
            following=self.user2
        )
        self.assertEqual(follow.follower, self.user1)
        self.assertEqual(follow.following, self.user2)
    
    def test_follow_unique(self):
        """Test that follow relationship is unique."""
        Follow.objects.create(follower=self.user1, following=self.user2)
        with self.assertRaises(Exception):
            Follow.objects.create(follower=self.user1, following=self.user2)


class CommunityViewTest(TestCase):
    """Tests for community views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='viewuser',
            password='testpass123'
        )
        self.group = Group.objects.create(
            name='Test Group',
            slug='test-group',
            creator=self.user
        )
        self.post = Post.objects.create(
            author=self.user,
            title='Test Post',
            content='Test content'
        )
    
    def test_group_list_view(self):
        """Test group list view."""
        response = self.client.get(reverse('community:group_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_group_detail_view(self):
        """Test group detail view."""
        response = self.client.get(
            reverse('community:group_detail', args=[self.group.slug])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_post_list_view(self):
        """Test post list view."""
        response = self.client.get(reverse('community:post_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_post_detail_view(self):
        """Test post detail view."""
        response = self.client.get(
            reverse('community:post_detail', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_like_post_api(self):
        """Test like post API."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.post(
            reverse('community:like_post', args=[self.post.pk])
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['liked'])
        self.assertEqual(data['like_count'], 1)
    
    def test_join_group_api(self):
        """Test join group API."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.post(
            reverse('community:join_group', args=[self.group.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.group.members.filter(id=self.user.id).exists())
