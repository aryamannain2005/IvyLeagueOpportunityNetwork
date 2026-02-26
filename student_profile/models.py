from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from classification.models import Category, DomainArea


class StudentProfile(models.Model):
    """Extended profile for students."""
    
    EDUCATION_LEVELS = [
        ('HIGH_SCHOOL', 'High School'),
        ('UNDERGRADUATE', 'Undergraduate'),
        ('GRADUATE', 'Graduate'),
        ('PHD', 'PhD'),
        ('POSTDOC', 'Postdoctoral'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    
    # Basic Information
    bio = models.TextField(blank=True, max_length=1000)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    
    # Academic Information
    education_level = models.CharField(max_length=20, choices=EDUCATION_LEVELS, default='UNDERGRADUATE')
    current_institution = models.CharField(max_length=200, blank=True)
    major = models.CharField(max_length=200, blank=True)
    minor = models.CharField(max_length=200, blank=True)
    gpa = models.FloatField(
        null=True, blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(4.0)]
    )
    expected_graduation = models.DateField(null=True, blank=True)
    
    # Interests and Preferences
    interested_categories = models.ManyToManyField(
        Category, blank=True, related_name='interested_students'
    )
    interested_domains = models.ManyToManyField(
        DomainArea, blank=True, related_name='interested_students'
    )
    preferred_universities = models.JSONField(default=list)  # List of university abbreviations
    
    # Notification Preferences
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    notification_frequency = models.CharField(
        max_length=20,
        choices=[('INSTANT', 'Instant'), ('DAILY', 'Daily'), ('WEEKLY', 'Weekly')],
        default='DAILY'
    )
    
    # Social Links
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    
    # Metadata
    is_profile_complete = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username}'s Profile"
    
    def calculate_profile_completion(self):
        """Calculate profile completion percentage."""
        fields = [
            self.bio, self.current_institution, self.major,
            self.education_level, self.gpa, self.expected_graduation
        ]
        filled = sum(1 for f in fields if f)
        return int((filled / len(fields)) * 100)


class Skill(models.Model):
    """Model representing a skill."""
    
    SKILL_LEVELS = [
        ('BEGINNER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('EXPERT', 'Expert'),
    ]
    
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, blank=True)  # e.g., 'Programming', 'Language'
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class StudentSkill(models.Model):
    """Model linking students to their skills with proficiency levels."""
    
    PROFICIENCY_LEVELS = [
        (1, 'Beginner'),
        (2, 'Elementary'),
        (3, 'Intermediate'),
        (4, 'Advanced'),
        (5, 'Expert'),
    ]
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='skills'
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    proficiency = models.IntegerField(choices=PROFICIENCY_LEVELS, default=1)
    years_experience = models.FloatField(default=0)
    is_verified = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['student', 'skill']
    
    def __str__(self):
        return f"{self.student.user.username} - {self.skill.name}"


class Education(models.Model):
    """Model representing educational history."""
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='education_history'
    )
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=100)
    field_of_study = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    gpa = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = 'Education'
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.degree} at {self.institution}"


class Experience(models.Model):
    """Model representing work/research experience."""
    
    EXPERIENCE_TYPES = [
        ('WORK', 'Work'),
        ('INTERNSHIP', 'Internship'),
        ('RESEARCH', 'Research'),
        ('VOLUNTEER', 'Volunteer'),
        ('PROJECT', 'Project'),
    ]
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='experiences'
    )
    title = models.CharField(max_length=200)
    organization = models.CharField(max_length=200)
    experience_type = models.CharField(max_length=20, choices=EXPERIENCE_TYPES)
    location = models.CharField(max_length=200, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    skills_used = models.ManyToManyField(Skill, blank=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.title} at {self.organization}"


class Achievement(models.Model):
    """Model representing achievements and awards."""
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='achievements'
    )
    title = models.CharField(max_length=200)
    issuer = models.CharField(max_length=200, blank=True)
    date_received = models.DateField()
    description = models.TextField(blank=True)
    certificate_url = models.URLField(blank=True)
    
    class Meta:
        ordering = ['-date_received']
    
    def __str__(self):
        return self.title


class SavedOpportunity(models.Model):
    """Model for tracking saved/bookmarked opportunities."""
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='saved_opportunities'
    )
    opportunity = models.ForeignKey(
        'opportunity_extraction.Opportunity',
        on_delete=models.CASCADE,
        related_name='saved_by'
    )
    notes = models.TextField(blank=True)
    is_interested = models.BooleanField(default=True)
    saved_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'opportunity']
        ordering = ['-saved_at']
    
    def __str__(self):
        return f"{self.student.user.username} saved {self.opportunity.title[:30]}"
