from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from student_profile.models import StudentProfile


class InCoScore(models.Model):
    """Model representing a student's InCoScore (Integrated Competency Score)."""
    
    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='incoscore'
    )
    
    # Overall score
    total_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    
    # Component scores (each out of 100)
    academic_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text='Score based on GPA, coursework, academic achievements'
    )
    research_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text='Score based on research experience, publications, projects'
    )
    extracurricular_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text='Score based on extracurricular activities and involvement'
    )
    leadership_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text='Score based on leadership positions and initiatives'
    )
    community_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)],
        help_text='Score based on community engagement and platform activity'
    )
    
    # Ranking
    global_rank = models.PositiveIntegerField(null=True, blank=True)
    percentile = models.FloatField(
        null=True, blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )
    
    # Score breakdown details
    score_breakdown = models.JSONField(
        default=dict,
        help_text='Detailed breakdown of how scores were calculated'
    )
    
    # Badges and achievements
    badges = models.JSONField(
        default=list,
        help_text='List of earned badges'
    )
    
    # Metadata
    last_calculated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-total_score']
        verbose_name = 'InCoScore'
        verbose_name_plural = 'InCoScores'
    
    def __str__(self):
        return f"{self.student.user.username}: {self.total_score:.1f}"


class ScoreHistory(models.Model):
    """Model to track score changes over time."""
    
    incoscore = models.ForeignKey(
        InCoScore,
        on_delete=models.CASCADE,
        related_name='history'
    )
    
    total_score = models.FloatField()
    academic_score = models.FloatField()
    research_score = models.FloatField()
    extracurricular_score = models.FloatField()
    leadership_score = models.FloatField()
    community_score = models.FloatField()
    
    global_rank = models.PositiveIntegerField(null=True, blank=True)
    
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-recorded_at']
        verbose_name_plural = 'Score Histories'
    
    def __str__(self):
        return f"{self.incoscore.student.user.username} - {self.total_score:.1f} at {self.recorded_at}"


class Badge(models.Model):
    """Model representing achievement badges."""
    
    BADGE_TYPES = [
        ('ACADEMIC', 'Academic Achievement'),
        ('RESEARCH', 'Research Excellence'),
        ('LEADERSHIP', 'Leadership'),
        ('COMMUNITY', 'Community Contributor'),
        ('MILESTONE', 'Milestone'),
        ('SPECIAL', 'Special Recognition'),
    ]
    
    BADGE_TIERS = [
        ('BRONZE', 'Bronze'),
        ('SILVER', 'Silver'),
        ('GOLD', 'Gold'),
        ('PLATINUM', 'Platinum'),
    ]
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField()
    badge_type = models.CharField(max_length=20, choices=BADGE_TYPES)
    tier = models.CharField(max_length=20, choices=BADGE_TIERS, default='BRONZE')
    
    # Badge icon
    icon = models.ImageField(upload_to='badge_icons/', blank=True)
    icon_class = models.CharField(max_length=50, blank=True, help_text='CSS class for icon')
    
    # Requirements
    requirement_description = models.TextField(blank=True)
    requirement_criteria = models.JSONField(
        default=dict,
        help_text='Criteria for earning this badge'
    )
    
    # Points awarded
    points_value = models.PositiveIntegerField(default=10)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['badge_type', 'tier', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_tier_display()})"


class EarnedBadge(models.Model):
    """Model representing badges earned by students."""
    
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='earned_badges'
    )
    badge = models.ForeignKey(
        Badge,
        on_delete=models.CASCADE,
        related_name='earners'
    )
    
    earned_at = models.DateTimeField(auto_now_add=True)
    is_displayed = models.BooleanField(default=True, help_text='Show on profile')
    
    class Meta:
        unique_together = ['student', 'badge']
        ordering = ['-earned_at']
    
    def __str__(self):
        return f"{self.student.user.username} earned {self.badge.name}"


class LeaderboardEntry(models.Model):
    """Model for caching leaderboard data."""
    
    LEADERBOARD_TYPES = [
        ('GLOBAL', 'Global'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
        ('UNIVERSITY', 'By University'),
        ('FIELD', 'By Field of Study'),
    ]
    
    leaderboard_type = models.CharField(max_length=20, choices=LEADERBOARD_TYPES)
    category = models.CharField(
        max_length=100, blank=True,
        help_text='Category filter (e.g., university name, field)'
    )
    
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='leaderboard_entries'
    )
    
    rank = models.PositiveIntegerField()
    score = models.FloatField()
    
    # Period for time-based leaderboards
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['leaderboard_type', 'rank']
        indexes = [
            models.Index(fields=['leaderboard_type', 'category', 'rank']),
        ]
    
    def __str__(self):
        return f"{self.get_leaderboard_type_display()} #{self.rank}: {self.student.user.username}"


class ScoreParameter(models.Model):
    """Model for configurable scoring parameters."""
    
    PARAMETER_CATEGORIES = [
        ('ACADEMIC', 'Academic'),
        ('RESEARCH', 'Research'),
        ('EXTRACURRICULAR', 'Extracurricular'),
        ('LEADERSHIP', 'Leadership'),
        ('COMMUNITY', 'Community'),
    ]
    
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    category = models.CharField(max_length=20, choices=PARAMETER_CATEGORIES)
    description = models.TextField(blank=True)
    
    # Scoring
    weight = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
        help_text='Weight multiplier for this parameter'
    )
    max_points = models.PositiveIntegerField(
        default=100,
        help_text='Maximum points achievable for this parameter'
    )
    
    # Calculation method
    calculation_method = models.CharField(
        max_length=50,
        default='linear',
        help_text='Method used to calculate score (linear, logarithmic, etc.)'
    )
    calculation_config = models.JSONField(
        default=dict,
        help_text='Configuration for the calculation method'
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['category', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"
