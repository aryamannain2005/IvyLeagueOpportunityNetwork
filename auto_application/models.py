from django.db import models
from django.contrib.auth.models import User
from student_profile.models import StudentProfile
from opportunity_extraction.models import Opportunity


class FormTemplate(models.Model):
    """Model representing a detected application form template."""
    
    FORM_TYPES = [
        ('SCHOLARSHIP', 'Scholarship Application'),
        ('FELLOWSHIP', 'Fellowship Application'),
        ('INTERNSHIP', 'Internship Application'),
        ('RESEARCH', 'Research Position Application'),
        ('GENERAL', 'General Application'),
    ]
    
    name = models.CharField(max_length=200)
    form_type = models.CharField(max_length=50, choices=FORM_TYPES, default='GENERAL')
    source_url = models.URLField()
    
    # Form structure
    detected_fields = models.JSONField(default=list, help_text='List of detected form fields')
    field_mappings = models.JSONField(default=dict, help_text='Mapping of form fields to student profile fields')
    
    # Metadata
    is_verified = models.BooleanField(default=False)
    success_rate = models.FloatField(default=0.0)
    times_used = models.IntegerField(default=0)
    last_detected = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-times_used']
    
    def __str__(self):
        return f"{self.name} ({self.get_form_type_display()})"


class FormField(models.Model):
    """Model representing a single form field."""
    
    FIELD_TYPES = [
        ('TEXT', 'Text Input'),
        ('EMAIL', 'Email'),
        ('PHONE', 'Phone Number'),
        ('DATE', 'Date'),
        ('SELECT', 'Dropdown Select'),
        ('RADIO', 'Radio Buttons'),
        ('CHECKBOX', 'Checkbox'),
        ('TEXTAREA', 'Text Area'),
        ('FILE', 'File Upload'),
        ('NUMBER', 'Number'),
    ]
    
    PROFILE_MAPPINGS = [
        ('first_name', 'First Name'),
        ('last_name', 'Last Name'),
        ('email', 'Email'),
        ('phone', 'Phone'),
        ('date_of_birth', 'Date of Birth'),
        ('institution', 'Current Institution'),
        ('major', 'Major'),
        ('gpa', 'GPA'),
        ('graduation_date', 'Expected Graduation'),
        ('bio', 'Bio/Personal Statement'),
        ('linkedin', 'LinkedIn URL'),
        ('github', 'GitHub URL'),
        ('portfolio', 'Portfolio URL'),
        ('custom', 'Custom/Manual Entry'),
    ]
    
    template = models.ForeignKey(
        FormTemplate, on_delete=models.CASCADE, related_name='fields'
    )
    field_name = models.CharField(max_length=200)
    field_label = models.CharField(max_length=200, blank=True)
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES, default='TEXT')
    is_required = models.BooleanField(default=False)
    
    # Mapping to student profile
    profile_mapping = models.CharField(
        max_length=50, choices=PROFILE_MAPPINGS, default='custom'
    )
    default_value = models.TextField(blank=True)
    
    # Field attributes
    html_id = models.CharField(max_length=200, blank=True)
    html_name = models.CharField(max_length=200, blank=True)
    css_selector = models.CharField(max_length=500, blank=True)
    validation_pattern = models.CharField(max_length=500, blank=True)
    options = models.JSONField(default=list, help_text='Options for select/radio fields')
    
    class Meta:
        ordering = ['id']
    
    def __str__(self):
        return f"{self.field_label or self.field_name} ({self.get_field_type_display()})"


class Application(models.Model):
    """Model representing a submitted application."""
    
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('READY', 'Ready to Submit'),
        ('SUBMITTED', 'Submitted'),
        ('CONFIRMED', 'Submission Confirmed'),
        ('FAILED', 'Submission Failed'),
        ('WITHDRAWN', 'Withdrawn'),
    ]
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='applications'
    )
    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.CASCADE, related_name='applications'
    )
    form_template = models.ForeignKey(
        FormTemplate, on_delete=models.SET_NULL, null=True, blank=True
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    # Application data
    filled_data = models.JSONField(default=dict, help_text='Data filled in the form')
    custom_responses = models.JSONField(default=dict, help_text='Custom essay/response data')
    attachments = models.JSONField(default=list, help_text='List of attached file paths')
    
    # Submission tracking
    submitted_at = models.DateTimeField(null=True, blank=True)
    confirmation_number = models.CharField(max_length=100, blank=True)
    submission_response = models.TextField(blank=True)
    
    # Notes and tracking
    notes = models.TextField(blank=True)
    reminder_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'opportunity']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.user.username} - {self.opportunity.title[:30]}"


class ApplicationDocument(models.Model):
    """Model for storing application documents."""
    
    DOCUMENT_TYPES = [
        ('RESUME', 'Resume/CV'),
        ('COVER_LETTER', 'Cover Letter'),
        ('TRANSCRIPT', 'Transcript'),
        ('RECOMMENDATION', 'Recommendation Letter'),
        ('ESSAY', 'Essay'),
        ('PORTFOLIO', 'Portfolio'),
        ('CERTIFICATE', 'Certificate'),
        ('OTHER', 'Other'),
    ]
    
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name='documents'
    )
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to='application_documents/')
    description = models.TextField(blank=True)
    is_default = models.BooleanField(default=False, help_text='Use as default for this document type')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.name} ({self.get_document_type_display()})"


class ApplicationLog(models.Model):
    """Model for logging application activities."""
    
    ACTION_TYPES = [
        ('CREATED', 'Application Created'),
        ('UPDATED', 'Application Updated'),
        ('AUTOFILLED', 'Form Auto-filled'),
        ('SUBMITTED', 'Application Submitted'),
        ('FAILED', 'Submission Failed'),
        ('CONFIRMED', 'Submission Confirmed'),
    ]
    
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name='logs'
    )
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.application} - {self.get_action_display()}"
