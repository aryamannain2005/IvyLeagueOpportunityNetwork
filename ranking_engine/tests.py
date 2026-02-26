"""
Tests for the ranking_engine app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import (
    InCoScore, ScoreHistory, Badge, EarnedBadge,
    LeaderboardEntry, ScoreParameter
)
from .scoring import InCoScoreCalculator, LeaderboardManager
from student_profile.models import StudentProfile


class InCoScoreModelTest(TestCase):
    """Tests for the InCoScore model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='scoreuser',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            gpa=3.8
        )
        self.incoscore = InCoScore.objects.create(
            student=self.profile,
            total_score=75.5,
            academic_score=80.0,
            research_score=70.0,
            extracurricular_score=75.0,
            leadership_score=65.0,
            community_score=60.0
        )
    
    def test_incoscore_creation(self):
        """Test InCoScore is created correctly."""
        self.assertEqual(self.incoscore.total_score, 75.5)
        self.assertEqual(self.incoscore.student, self.profile)
    
    def test_incoscore_str(self):
        """Test InCoScore string representation."""
        self.assertIn('scoreuser', str(self.incoscore))
        self.assertIn('75.5', str(self.incoscore))


class BadgeModelTest(TestCase):
    """Tests for the Badge model."""
    
    def setUp(self):
        self.badge = Badge.objects.create(
            name='Research Star',
            slug='research-star',
            description='Awarded for outstanding research contributions',
            badge_type='RESEARCH',
            tier='GOLD',
            points_value=50
        )
    
    def test_badge_creation(self):
        """Test badge is created correctly."""
        self.assertEqual(self.badge.name, 'Research Star')
        self.assertEqual(self.badge.tier, 'GOLD')
        self.assertEqual(self.badge.points_value, 50)
    
    def test_badge_str(self):
        """Test badge string representation."""
        self.assertIn('Research Star', str(self.badge))
        self.assertIn('Gold', str(self.badge))


class EarnedBadgeModelTest(TestCase):
    """Tests for the EarnedBadge model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='badgeearner',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.badge = Badge.objects.create(
            name='First Steps',
            slug='first-steps',
            badge_type='MILESTONE',
            tier='BRONZE'
        )
    
    def test_earn_badge(self):
        """Test earning a badge."""
        earned = EarnedBadge.objects.create(
            student=self.profile,
            badge=self.badge
        )
        self.assertEqual(earned.student, self.profile)
        self.assertEqual(earned.badge, self.badge)
        self.assertTrue(earned.is_displayed)
    
    def test_unique_badge_per_student(self):
        """Test that a student can only earn each badge once."""
        EarnedBadge.objects.create(student=self.profile, badge=self.badge)
        with self.assertRaises(Exception):
            EarnedBadge.objects.create(student=self.profile, badge=self.badge)


class InCoScoreCalculatorTest(TestCase):
    """Tests for the InCoScoreCalculator."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='calcuser',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            gpa=3.5,
            current_institution='MIT',
            major='Computer Science'
        )
    
    def test_calculator_initialization(self):
        """Test calculator initializes correctly."""
        calculator = InCoScoreCalculator(self.profile)
        self.assertEqual(calculator.student, self.profile)
        self.assertIsNotNone(calculator.weights)
    
    def test_calculate_score(self):
        """Test score calculation."""
        calculator = InCoScoreCalculator(self.profile)
        result = calculator.calculate(save=False)
        
        self.assertIn('total_score', result)
        self.assertIn('academic_score', result)
        self.assertIn('research_score', result)
        self.assertIn('breakdown', result)
        
        # Scores should be between 0 and 100
        self.assertGreaterEqual(result['total_score'], 0)
        self.assertLessEqual(result['total_score'], 100)
    
    def test_calculate_and_save(self):
        """Test score calculation with saving."""
        calculator = InCoScoreCalculator(self.profile)
        result = calculator.calculate(save=True)
        
        # Check that InCoScore was created
        self.assertTrue(InCoScore.objects.filter(student=self.profile).exists())
        
        # Check that history was created
        incoscore = self.profile.incoscore
        self.assertTrue(incoscore.history.exists())
    
    def test_academic_score_with_gpa(self):
        """Test academic score calculation with GPA."""
        calculator = InCoScoreCalculator(self.profile)
        academic_score = calculator._calculate_academic_score()
        
        # With GPA of 3.5, should have some academic score
        self.assertGreater(academic_score, 0)


class LeaderboardManagerTest(TestCase):
    """Tests for the LeaderboardManager."""
    
    def setUp(self):
        # Create multiple users with scores
        for i in range(5):
            user = User.objects.create_user(
                username=f'leaderuser{i}',
                password='testpass123'
            )
            profile = StudentProfile.objects.create(user=user)
            InCoScore.objects.create(
                student=profile,
                total_score=50 + i * 10  # Scores: 50, 60, 70, 80, 90
            )
    
    def test_update_global_leaderboard(self):
        """Test updating the global leaderboard."""
        count = LeaderboardManager.update_global_leaderboard()
        self.assertEqual(count, 5)
        
        # Check entries were created
        entries = LeaderboardEntry.objects.filter(leaderboard_type='GLOBAL')
        self.assertEqual(entries.count(), 5)
        
        # Check ranking order
        top_entry = entries.first()
        self.assertEqual(top_entry.rank, 1)
        self.assertEqual(top_entry.score, 90)  # Highest score
    
    def test_get_leaderboard(self):
        """Test getting leaderboard entries."""
        LeaderboardManager.update_global_leaderboard()
        
        entries = LeaderboardManager.get_leaderboard(limit=3)
        self.assertEqual(len(entries), 3)
    
    def test_get_student_rank(self):
        """Test getting a student's rank."""
        LeaderboardManager.update_global_leaderboard()
        
        profile = StudentProfile.objects.first()
        rank_info = LeaderboardManager.get_student_rank(profile)
        
        self.assertIsNotNone(rank_info)
        self.assertIn('global_rank', rank_info)
        self.assertIn('total_score', rank_info)


class RankingViewTest(TestCase):
    """Tests for ranking views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='viewuser',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.incoscore = InCoScore.objects.create(
            student=self.profile,
            total_score=75.0
        )
        self.badge = Badge.objects.create(
            name='Test Badge',
            slug='test-badge',
            badge_type='ACADEMIC',
            tier='BRONZE'
        )
    
    def test_leaderboard_view(self):
        """Test leaderboard view."""
        LeaderboardManager.update_global_leaderboard()
        response = self.client.get(reverse('ranking_engine:leaderboard'))
        self.assertEqual(response.status_code, 200)
    
    def test_my_score_view_requires_login(self):
        """Test that my score view requires login."""
        response = self.client.get(reverse('ranking_engine:my_score'))
        self.assertEqual(response.status_code, 302)
    
    def test_my_score_view_authenticated(self):
        """Test my score view when authenticated."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.get(reverse('ranking_engine:my_score'))
        self.assertEqual(response.status_code, 200)
    
    def test_badge_list_view(self):
        """Test badge list view."""
        response = self.client.get(reverse('ranking_engine:badge_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_badge_detail_view(self):
        """Test badge detail view."""
        response = self.client.get(
            reverse('ranking_engine:badge_detail', args=[self.badge.slug])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_calculate_score_api(self):
        """Test calculate score API."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.post(reverse('ranking_engine:calculate_score'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('total_score', data)
    
    def test_leaderboard_api(self):
        """Test leaderboard API."""
        LeaderboardManager.update_global_leaderboard()
        response = self.client.get(reverse('ranking_engine:leaderboard_api'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('entries', data)
