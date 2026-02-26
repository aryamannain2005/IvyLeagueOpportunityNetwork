"""
Tests for the classification app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Category, DomainArea, ClassificationResult, TrainingData
from .classifier import TextPreprocessor, OpportunityClassifier
from opportunity_extraction.models import University, Opportunity


class CategoryModelTest(TestCase):
    """Tests for the Category model."""
    
    def setUp(self):
        self.parent_category = Category.objects.create(
            name='Academic',
            slug='academic',
            description='Academic opportunities'
        )
        self.child_category = Category.objects.create(
            name='Research',
            slug='research',
            description='Research opportunities',
            parent=self.parent_category
        )
    
    def test_category_creation(self):
        """Test category is created correctly."""
        self.assertEqual(self.parent_category.name, 'Academic')
        self.assertTrue(self.parent_category.is_active)
    
    def test_category_str(self):
        """Test category string representation."""
        self.assertEqual(str(self.parent_category), 'Academic')
    
    def test_category_full_path(self):
        """Test category full path generation."""
        self.assertEqual(self.child_category.get_full_path(), 'Academic > Research')


class DomainAreaModelTest(TestCase):
    """Tests for the DomainArea model."""
    
    def setUp(self):
        self.domain = DomainArea.objects.create(
            name='Computer Science',
            domain_type='STEM',
            description='CS related opportunities'
        )
    
    def test_domain_creation(self):
        """Test domain area is created correctly."""
        self.assertEqual(self.domain.name, 'Computer Science')
        self.assertEqual(self.domain.domain_type, 'STEM')
    
    def test_domain_str(self):
        """Test domain area string representation."""
        self.assertIn('Computer Science', str(self.domain))


class TextPreprocessorTest(TestCase):
    """Tests for the TextPreprocessor class."""
    
    def setUp(self):
        self.preprocessor = TextPreprocessor()
    
    def test_preprocess_removes_urls(self):
        """Test that URLs are removed from text."""
        text = "Check out https://www.example.com for more info"
        processed = self.preprocessor.preprocess(text)
        self.assertNotIn('https', processed)
        self.assertNotIn('example', processed)
    
    def test_preprocess_lowercase(self):
        """Test that text is converted to lowercase."""
        text = "UPPERCASE TEXT Here"
        processed = self.preprocessor.preprocess(text)
        self.assertEqual(processed, processed.lower())
    
    def test_extract_keywords(self):
        """Test keyword extraction."""
        text = "Research fellowship opportunity for graduate students in computer science"
        keywords = self.preprocessor.extract_keywords(text, top_n=5)
        self.assertIsInstance(keywords, list)
        self.assertLessEqual(len(keywords), 5)


class OpportunityClassifierTest(TestCase):
    """Tests for the OpportunityClassifier class."""
    
    def setUp(self):
        self.university = University.objects.create(
            name='Harvard University',
            abbreviation='HARVARD',
            website_url='https://www.harvard.edu'
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Summer Research Fellowship',
            description='A prestigious research fellowship for undergraduate students.',
            source_url='https://www.harvard.edu/fellowship'
        )
        self.classifier = OpportunityClassifier()
    
    def test_classifier_initialization(self):
        """Test classifier initializes correctly."""
        self.assertIsNotNone(self.classifier.preprocessor)
    
    def test_keyword_classify(self):
        """Test keyword-based classification."""
        text = "This is a scholarship opportunity for students"
        category, confidence, scores = self.classifier._keyword_classify(text)
        self.assertIsInstance(category, str)
        self.assertIsInstance(confidence, float)
        self.assertIsInstance(scores, dict)
    
    def test_classify_opportunity(self):
        """Test classifying an opportunity."""
        result = self.classifier.classify(self.opportunity)
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.opportunity, self.opportunity)
        self.assertIsNotNone(result.primary_category)


class ClassificationViewTest(TestCase):
    """Tests for classification views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.category = Category.objects.create(
            name='Fellowship',
            slug='fellowship'
        )
    
    def test_category_list_view(self):
        """Test category list view."""
        response = self.client.get(reverse('classification:category_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_category_detail_view(self):
        """Test category detail view."""
        response = self.client.get(
            reverse('classification:category_detail', args=[self.category.slug])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_classification_stats_api(self):
        """Test classification stats API."""
        response = self.client.get(reverse('classification:classification_stats'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('total_classifications', data)
