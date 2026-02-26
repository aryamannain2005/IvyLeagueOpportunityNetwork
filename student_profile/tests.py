"""
Tests for the student_profile app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import (
    StudentProfile, Skill, StudentSkill, Education,
    Experience, Achievement, SavedOpportunity
)
from .recommendations import RecommendationEngine
from opportunity_extraction.models import University, Opportunity
from classification.models import Category


class StudentProfileModelTest(TestCase):
    """Tests for the StudentProfile model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='teststudent',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            education_level='UNDERGRADUATE',
            current_institution='MIT',
            major='Computer Science',
            gpa=3.8
        )
    
    def test_profile_creation(self):
        """Test profile is created correctly."""
        self.assertEqual(self.profile.user, self.user)
        self.assertEqual(self.profile.education_level, 'UNDERGRADUATE')
        self.assertEqual(self.profile.major, 'Computer Science')
    
    def test_profile_str(self):
        """Test profile string representation."""
        self.assertIn('teststudent', str(self.profile))
    
    def test_profile_completion(self):
        """Test profile completion calculation."""
        completion = self.profile.calculate_profile_completion()
        self.assertIsInstance(completion, int)
        self.assertGreaterEqual(completion, 0)
        self.assertLessEqual(completion, 100)


class SkillModelTest(TestCase):
    """Tests for the Skill model."""
    
    def setUp(self):
        self.skill = Skill.objects.create(
            name='Python',
            category='Programming'
        )
    
    def test_skill_creation(self):
        """Test skill is created correctly."""
        self.assertEqual(self.skill.name, 'Python')
        self.assertEqual(self.skill.category, 'Programming')
    
    def test_skill_str(self):
        """Test skill string representation."""
        self.assertEqual(str(self.skill), 'Python')


class StudentSkillModelTest(TestCase):
    """Tests for the StudentSkill model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='skillstudent',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.skill = Skill.objects.create(name='Machine Learning')
        self.student_skill = StudentSkill.objects.create(
            student=self.profile,
            skill=self.skill,
            proficiency=4,
            years_experience=2.5
        )
    
    def test_student_skill_creation(self):
        """Test student skill is created correctly."""
        self.assertEqual(self.student_skill.proficiency, 4)
        self.assertEqual(self.student_skill.years_experience, 2.5)
    
    def test_student_skill_unique(self):
        """Test that student-skill combination is unique."""
        with self.assertRaises(Exception):
            StudentSkill.objects.create(
                student=self.profile,
                skill=self.skill,
                proficiency=3
            )


class RecommendationEngineTest(TestCase):
    """Tests for the RecommendationEngine."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='recstudent',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            preferred_universities=['HARVARD', 'YALE']
        )
        self.university = University.objects.create(
            name='Harvard University',
            abbreviation='HARVARD',
            website_url='https://www.harvard.edu'
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Research Fellowship',
            description='A great research opportunity',
            source_url='https://www.harvard.edu/fellowship'
        )
    
    def test_engine_initialization(self):
        """Test recommendation engine initializes correctly."""
        engine = RecommendationEngine(self.profile)
        self.assertEqual(engine.student, self.profile)
    
    def test_get_recommendations(self):
        """Test getting recommendations."""
        engine = RecommendationEngine(self.profile)
        recommendations = engine.get_recommendations(limit=10)
        self.assertIsInstance(recommendations, list)
    
    def test_university_score(self):
        """Test university preference scoring."""
        engine = RecommendationEngine(self.profile)
        score = engine._calculate_university_score(self.opportunity)
        self.assertEqual(score, 1.0)  # Harvard is in preferred universities


class ProfileViewTest(TestCase):
    """Tests for profile views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='viewstudent',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
    
    def test_profile_detail_requires_login(self):
        """Test that profile detail requires login."""
        response = self.client.get(reverse('student_profile:profile_detail'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_profile_detail_authenticated(self):
        """Test profile detail view when authenticated."""
        self.client.login(username='viewstudent', password='testpass123')
        response = self.client.get(reverse('student_profile:profile_detail'))
        self.assertEqual(response.status_code, 200)
    
    def test_skill_list_view(self):
        """Test skill list view."""
        Skill.objects.create(name='Python')
        response = self.client.get(reverse('student_profile:skill_list'))
        self.assertEqual(response.status_code, 200)
