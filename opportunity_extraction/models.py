from django.db import models
from django.utils import timezone


class University(models.Model):
    """Model representing an Ivy League university."""
    
    IVY_LEAGUE_CHOICES = [
        ('HARVARD', 'Harvard University'),
        ('YALE', 'Yale University'),
        ('PRINCETON', 'Princeton University'),
        ('COLUMBIA', 'Columbia University'),
        ('PENN', 'University of Pennsylvania'),
        ('BROWN', 'Brown University'),
        ('DARTMOUTH', 'Dartmouth College'),
        ('CORNELL', 'Cornell University'),
    ]
    
    name = models.CharField(max_length=200)
    abbreviation = models.CharField(max_length=20, choices=IVY_LEAGUE_CHOICES, unique=True)
    website_url = models.URLField()
    opportunities_url = models.URLField(blank=True)
    scraping_selector = models.JSONField(default=dict, help_text='CSS selectors for scraping')
    is_active = models.BooleanField(default=True)
    last_scraped = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Universities'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Opportunity(models.Model):
    """Model representing an opportunity from an Ivy League university."""
    
    OPPORTUNITY_TYPES = [
        ('SCHOLARSHIP', 'Scholarship'),
        ('FELLOWSHIP', 'Fellowship'),
        ('INTERNSHIP', 'Internship'),
        ('RESEARCH', 'Research Position'),
        ('PROGRAM', 'Academic Program'),
        ('COMPETITION', 'Competition'),
        ('CONFERENCE', 'Conference'),
        ('WORKSHOP', 'Workshop'),
        ('GRANT', 'Grant'),
        ('OTHER', 'Other'),
    ]
    
    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name='opportunities')
    title = models.CharField(max_length=500)
    description = models.TextField()
    opportunity_type = models.CharField(max_length=50, choices=OPPORTUNITY_TYPES, default='OTHER')
    eligibility = models.TextField(blank=True)
    benefits = models.TextField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    application_url = models.URLField(blank=True)
    source_url = models.URLField()
    
    # Change detection fields
    content_hash = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)
    is_new = models.BooleanField(default=True)
    last_seen = models.DateTimeField(default=timezone.now)
    
    # Metadata
    raw_html = models.TextField(blank=True)
    extracted_data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Opportunities'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['university', 'opportunity_type']),
            models.Index(fields=['deadline']),
            models.Index(fields=['is_active', 'is_new']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.university.abbreviation}"


class ScrapingLog(models.Model):
    """Model to track scraping activities and results."""
    
    STATUS_CHOICES = [
        ('STARTED', 'Started'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('PARTIAL', 'Partial Success'),
    ]
    
    university = models.ForeignKey(University, on_delete=models.CASCADE, related_name='scraping_logs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='STARTED')
    opportunities_found = models.IntegerField(default=0)
    new_opportunities = models.IntegerField(default=0)
    updated_opportunities = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.university.abbreviation} - {self.status} - {self.started_at}"
