"""
Tests for the opportunity_extraction app.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch, MagicMock
from .models import University, Opportunity, ScrapingLog
from .scraper import OpportunityScraper, ChangeDetector


class UniversityModelTest(TestCase):
    """Tests for the University model."""
    
    def setUp(self):
        self.university = University.objects.create(
            name='Harvard University',
            abbreviation='HARVARD',
            website_url='https://www.harvard.edu',
            opportunities_url='https://www.harvard.edu/opportunities',
        )
    
    def test_university_creation(self):
        """Test university is created correctly."""
        self.assertEqual(self.university.name, 'Harvard University')
        self.assertEqual(self.university.abbreviation, 'HARVARD')
        self.assertTrue(self.university.is_active)
    
    def test_university_str(self):
        """Test university string representation."""
        self.assertEqual(str(self.university), 'Harvard University')


class OpportunityModelTest(TestCase):
    """Tests for the Opportunity model."""
    
    def setUp(self):
        self.university = University.objects.create(
            name='Yale University',
            abbreviation='YALE',
            website_url='https://www.yale.edu',
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Summer Research Fellowship',
            description='A prestigious research opportunity for undergraduates.',
            opportunity_type='FELLOWSHIP',
            source_url='https://www.yale.edu/fellowship',
            deadline=timezone.now() + timezone.timedelta(days=30),
        )
    
    def test_opportunity_creation(self):
        """Test opportunity is created correctly."""
        self.assertEqual(self.opportunity.title, 'Summer Research Fellowship')
        self.assertEqual(self.opportunity.university, self.university)
        self.assertTrue(self.opportunity.is_active)
        self.assertTrue(self.opportunity.is_new)
    
    def test_opportunity_str(self):
        """Test opportunity string representation."""
        expected = 'Summer Research Fellowship - YALE'
        self.assertEqual(str(self.opportunity), expected)


class OpportunityViewTest(TestCase):
    """Tests for opportunity views."""
    
    def setUp(self):
        self.client = Client()
        self.university = University.objects.create(
            name='Princeton University',
            abbreviation='PRINCETON',
            website_url='https://www.princeton.edu',
        )
        self.opportunity = Opportunity.objects.create(
            university=self.university,
            title='Undergraduate Research Grant',
            description='Funding for student research projects.',
            opportunity_type='GRANT',
            source_url='https://www.princeton.edu/grant',
        )
    
    def test_opportunity_list_view(self):
        """Test opportunity list view."""
        response = self.client.get(reverse('opportunity_extraction:opportunity_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Undergraduate Research Grant')
    
    def test_opportunity_detail_view(self):
        """Test opportunity detail view."""
        response = self.client.get(
            reverse('opportunity_extraction:opportunity_detail', args=[self.opportunity.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Undergraduate Research Grant')
    
    def test_opportunity_filter_by_university(self):
        """Test filtering opportunities by university."""
        response = self.client.get(
            reverse('opportunity_extraction:opportunity_list'),
            {'university': 'PRINCETON'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Undergraduate Research Grant')


class ScraperTest(TestCase):
    """Tests for the scraper module."""
    
    def setUp(self):
        self.university = University.objects.create(
            name='Columbia University',
            abbreviation='COLUMBIA',
            website_url='https://www.columbia.edu',
            scraping_selector={
                'container': '.opportunity',
                'title': 'h3',
                'description': 'p',
                'link': 'a',
            }
        )
    
    @patch('opportunity_extraction.scraper.requests.Session')
    def test_scraper_initialization(self, mock_session):
        """Test scraper initializes correctly."""
        scraper = OpportunityScraper(self.university)
        self.assertEqual(scraper.university, self.university)
    
    def test_hash_generation(self):
        """Test content hash generation."""
        scraper = OpportunityScraper(self.university)
        data = {'title': 'Test', 'description': 'Description'}
        hash1 = scraper._generate_hash(data)
        hash2 = scraper._generate_hash(data)
        self.assertEqual(hash1, hash2)
        
        data2 = {'title': 'Different', 'description': 'Description'}
        hash3 = scraper._generate_hash(data2)
        self.assertNotEqual(hash1, hash3)


class ChangeDetectorTest(TestCase):
    """Tests for the change detector."""
    
    def setUp(self):
        self.university = University.objects.create(
            name='Brown University',
            abbreviation='BROWN',
            website_url='https://www.brown.edu',
        )
    
    def test_detect_stale_opportunities(self):
        """Test detection of stale opportunities."""
        # Create an old opportunity
        old_opp = Opportunity.objects.create(
            university=self.university,
            title='Old Opportunity',
            description='This is old.',
            source_url='https://www.brown.edu/old',
            last_seen=timezone.now() - timezone.timedelta(days=10),
        )
        
        result = ChangeDetector.detect_changes(self.university)
        
        old_opp.refresh_from_db()
        self.assertFalse(old_opp.is_active)
        self.assertEqual(result['stale_opportunities'], 1)
