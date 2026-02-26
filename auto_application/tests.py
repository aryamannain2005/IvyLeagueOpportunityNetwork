"""
Tests for the auto_application app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from unittest.mock import patch, MagicMock
from .models import (
    FormTemplate, FormField, Application,
    ApplicationDocument, ApplicationLog
)
from .form_detector import FormDetector, FormAutoFiller
from student_profile.models import StudentProfile
from opportunity_extraction.models import University, Opportunity


class FormTemplateModelTest(TestCase):
    """Tests for the FormTemplate model."""
    
    def setUp(self):
        self.template = FormTemplate.objects.create(
            name='Harvard Fellowship Application',
            form_type='FELLOWSHIP',
            source_url='https://www.harvard.edu/apply'
        )
    
    def test_template_creation(self):
        """Test template is created correctly."""
        self.assertEqual(self.template.name, 'Harvard Fellowship Application')
        self.assertEqual(self.template.form_type, 'FELLOWSHIP')
        self.assertFalse(self.template.is_verified)
    
    def test_template_str(self):
        """Test template string representation."""
        self.assertIn('Harvard Fellowship Application', str(self.template))


class FormFieldModelTest(TestCase):
    """Tests for the FormField model."""
    
    def setUp(self):
        self.template = FormTemplate.objects.create(
            name='Test Form',
            source_url='https://example.com/form'
        )
        self.field = FormField.objects.create(
            template=self.template,
            field_name='email',
            field_label='Email Address',
            field_type='EMAIL',
            is_required=True,
            profile_mapping='email'
        )
    
    def test_field_creation(self):
        """Test field is created correctly."""
        self.assertEqual(self.field.field_name, 'email')
        self.assertEqual(self.field.field_type, 'EMAIL')
        self.assertTrue(self.field.is_required)
    
    def test_field_str(self):
        """Test field string representation."""
        self.assertIn('Email Address', str(self.field))


class ApplicationModelTest(TestCase):
    """Tests for the Application model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='applicant',
            email='applicant@example.com',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.university = University.objects.create(
            name='Yale University',
            abbreviation='YALE',
            website_url='https://www.yale.edu'
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Research Grant',
            description='A research grant opportunity',
            source_url='https://www.yale.edu/grant'
        )
        self.application = Application.objects.create(
            student=self.profile,
            opportunity=self.opportunity,
            status='DRAFT'
        )
    
    def test_application_creation(self):
        """Test application is created correctly."""
        self.assertEqual(self.application.student, self.profile)
        self.assertEqual(self.application.opportunity, self.opportunity)
        self.assertEqual(self.application.status, 'DRAFT')
    
    def test_application_str(self):
        """Test application string representation."""
        self.assertIn('applicant', str(self.application))
    
    def test_application_unique_constraint(self):
        """Test that student-opportunity combination is unique."""
        with self.assertRaises(Exception):
            Application.objects.create(
                student=self.profile,
                opportunity=self.opportunity
            )


class FormDetectorTest(TestCase):
    """Tests for the FormDetector class."""
    
    def test_detector_initialization(self):
        """Test detector initializes correctly."""
        detector = FormDetector('https://example.com/form')
        self.assertEqual(detector.url, 'https://example.com/form')
    
    def test_field_type_mapping(self):
        """Test field type mapping."""
        detector = FormDetector('https://example.com')
        
        self.assertEqual(detector._map_field_type('input', 'email'), 'EMAIL')
        self.assertEqual(detector._map_field_type('input', 'tel'), 'PHONE')
        self.assertEqual(detector._map_field_type('select', 'text'), 'SELECT')
        self.assertEqual(detector._map_field_type('textarea', 'text'), 'TEXTAREA')
    
    def test_detect_mapping(self):
        """Test profile mapping detection."""
        detector = FormDetector('https://example.com')
        
        field_data = {
            'name': 'user_email',
            'id': 'email_field',
            'label': 'Your Email',
            'placeholder': 'Enter email'
        }
        mapping = detector._detect_mapping(field_data)
        self.assertEqual(mapping, 'email')


class FormAutoFillerTest(TestCase):
    """Tests for the FormAutoFiller class."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='filluser',
            email='fill@example.com',
            first_name='John',
            last_name='Doe',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(
            user=self.user,
            phone='555-1234',
            current_institution='MIT',
            major='Computer Science',
            gpa=3.9
        )
    
    def test_filler_initialization(self):
        """Test filler initializes correctly."""
        filler = FormAutoFiller(self.profile)
        self.assertEqual(filler.student, self.profile)
        self.assertEqual(filler.user, self.user)
    
    def test_get_field_value(self):
        """Test getting field values from profile."""
        filler = FormAutoFiller(self.profile)
        
        self.assertEqual(filler._get_field_value('first_name'), 'John')
        self.assertEqual(filler._get_field_value('last_name'), 'Doe')
        self.assertEqual(filler._get_field_value('email'), 'fill@example.com')
        self.assertEqual(filler._get_field_value('institution'), 'MIT')
        self.assertEqual(filler._get_field_value('major'), 'Computer Science')


class ApplicationViewTest(TestCase):
    """Tests for application views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='viewuser',
            password='testpass123'
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.university = University.objects.create(
            name='Princeton University',
            abbreviation='PRINCETON',
            website_url='https://www.princeton.edu'
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Summer Program',
            description='A summer program',
            source_url='https://www.princeton.edu/summer'
        )
    
    def test_application_list_requires_login(self):
        """Test that application list requires login."""
        response = self.client.get(reverse('auto_application:application_list'))
        self.assertEqual(response.status_code, 302)
    
    def test_application_list_authenticated(self):
        """Test application list view when authenticated."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.get(reverse('auto_application:application_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_create_application(self):
        """Test creating an application."""
        self.client.login(username='viewuser', password='testpass123')
        response = self.client.post(
            reverse('auto_application:application_create', args=[self.opportunity.id]),
            {'notes': 'Test application'}
        )
        self.assertEqual(response.status_code, 302)  # Redirect on success
        self.assertTrue(Application.objects.filter(
            student=self.profile,
            opportunity=self.opportunity
        ).exists())
