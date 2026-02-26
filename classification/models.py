from django.db import models
from opportunity_extraction.models import Opportunity


class Category(models.Model):
    """Model representing a classification category."""
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategories'
    )
    keywords = models.JSONField(default=list, help_text='Keywords associated with this category')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_full_path(self):
        """Get the full category path including parents."""
        if self.parent:
            return f"{self.parent.get_full_path()} > {self.name}"
        return self.name


class DomainArea(models.Model):
    """Model representing academic/professional domain areas."""
    
    DOMAIN_TYPES = [
        ('STEM', 'Science, Technology, Engineering, Mathematics'),
        ('HUMANITIES', 'Humanities'),
        ('SOCIAL_SCIENCES', 'Social Sciences'),
        ('BUSINESS', 'Business & Economics'),
        ('ARTS', 'Arts & Design'),
        ('HEALTH', 'Health & Medicine'),
        ('LAW', 'Law & Policy'),
        ('INTERDISCIPLINARY', 'Interdisciplinary'),
    ]
    
    name = models.CharField(max_length=100)
    domain_type = models.CharField(max_length=50, choices=DOMAIN_TYPES)
    description = models.TextField(blank=True)
    related_fields = models.JSONField(default=list)
    
    class Meta:
        ordering = ['domain_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_domain_type_display()})"


class ClassificationResult(models.Model):
    """Model storing classification results for opportunities."""
    
    opportunity = models.OneToOneField(
        Opportunity,
        on_delete=models.CASCADE,
        related_name='classification'
    )
    primary_category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='primary_classifications'
    )
    secondary_categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name='secondary_classifications'
    )
    domain_areas = models.ManyToManyField(
        DomainArea,
        blank=True,
        related_name='classifications'
    )
    
    # Classification confidence scores
    confidence_score = models.FloatField(default=0.0)
    category_scores = models.JSONField(default=dict)
    
    # NLP extracted features
    extracted_keywords = models.JSONField(default=list)
    extracted_entities = models.JSONField(default=dict)
    sentiment_score = models.FloatField(default=0.0)
    
    # Processing metadata
    model_version = models.CharField(max_length=50, blank=True)
    processing_time = models.FloatField(default=0.0)  # in seconds
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-confidence_score']
    
    def __str__(self):
        return f"Classification for: {self.opportunity.title[:50]}"


class TrainingData(models.Model):
    """Model for storing training data for the classifier."""
    
    text = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    domain_area = models.ForeignKey(
        DomainArea,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    source = models.CharField(max_length=100, blank=True)
    is_validated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = 'Training Data'
    
    def __str__(self):
        return f"{self.text[:50]}... -> {self.category.name}"
