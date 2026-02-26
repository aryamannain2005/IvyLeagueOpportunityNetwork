from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import (
    FormTemplate, FormField, Application,
    ApplicationDocument, ApplicationLog
)
from .form_detector import FormDetector, FormAutoFiller
from student_profile.models import StudentProfile
from opportunity_extraction.models import Opportunity


class ApplicationListView(LoginRequiredMixin, ListView):
    """View to list all applications for the current user."""
    model = Application
    template_name = 'auto_application/application_list.html'
    context_object_name = 'applications'
    paginate_by = 20
    
    def get_queryset(self):
        return Application.objects.filter(
            student__user=self.request.user
        ).select_related('opportunity', 'opportunity__university')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_counts'] = {
            'draft': self.get_queryset().filter(status='DRAFT').count(),
            'submitted': self.get_queryset().filter(status='SUBMITTED').count(),
            'confirmed': self.get_queryset().filter(status='CONFIRMED').count(),
        }
        return context


class ApplicationDetailView(LoginRequiredMixin, DetailView):
    """View to display application details."""
    model = Application
    template_name = 'auto_application/application_detail.html'
    context_object_name = 'application'
    
    def get_queryset(self):
        return Application.objects.filter(student__user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['logs'] = self.object.logs.all()[:10]
        return context


class ApplicationCreateView(LoginRequiredMixin, CreateView):
    """View to create a new application."""
    model = Application
    template_name = 'auto_application/application_form.html'
    fields = ['notes', 'reminder_date']
    
    def dispatch(self, request, *args, **kwargs):
        self.opportunity = get_object_or_404(Opportunity, pk=kwargs['opportunity_id'])
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        profile = get_object_or_404(StudentProfile, user=self.request.user)
        form.instance.student = profile
        form.instance.opportunity = self.opportunity
        response = super().form_valid(form)
        
        # Log creation
        ApplicationLog.objects.create(
            application=self.object,
            action='CREATED',
            details=f'Application created for {self.opportunity.title}'
        )
        
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['opportunity'] = self.opportunity
        return context
    
    def get_success_url(self):
        return f'/applications/{self.object.pk}/'


class ApplicationUpdateView(LoginRequiredMixin, UpdateView):
    """View to update an application."""
    model = Application
    template_name = 'auto_application/application_form.html'
    fields = ['status', 'notes', 'reminder_date', 'custom_responses']
    
    def get_queryset(self):
        return Application.objects.filter(student__user=self.request.user)
    
    def form_valid(self, form):
        response = super().form_valid(form)
        
        ApplicationLog.objects.create(
            application=self.object,
            action='UPDATED',
            details='Application updated'
        )
        
        return response
    
    def get_success_url(self):
        return f'/applications/{self.object.pk}/'


class DocumentListView(LoginRequiredMixin, ListView):
    """View to list all documents for the current user."""
    model = ApplicationDocument
    template_name = 'auto_application/document_list.html'
    context_object_name = 'documents'
    
    def get_queryset(self):
        return ApplicationDocument.objects.filter(student__user=self.request.user)


class FormTemplateListView(LoginRequiredMixin, ListView):
    """View to list all form templates."""
    model = FormTemplate
    template_name = 'auto_application/template_list.html'
    context_object_name = 'templates'
    
    def get_queryset(self):
        return FormTemplate.objects.filter(is_verified=True)


@login_required
@require_POST
def detect_form(request):
    """API endpoint to detect forms on a URL."""
    url = request.POST.get('url')
    if not url:
        return JsonResponse({'error': 'URL is required'}, status=400)
    
    try:
        detector = FormDetector(url)
        forms = detector.detect_forms()
        
        return JsonResponse({
            'status': 'success',
            'forms_found': len(forms) if isinstance(forms, list) else 0,
            'forms': forms
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


@login_required
@require_POST
def save_form_template(request):
    """API endpoint to save a detected form as a template."""
    url = request.POST.get('url')
    name = request.POST.get('name')
    form_index = int(request.POST.get('form_index', 0))
    
    if not url:
        return JsonResponse({'error': 'URL is required'}, status=400)
    
    try:
        detector = FormDetector(url)
        forms = detector.detect_forms()
        
        if not forms or form_index >= len(forms):
            return JsonResponse({'error': 'Form not found'}, status=404)
        
        template = detector.save_template(forms[form_index], name=name)
        
        return JsonResponse({
            'status': 'success',
            'template_id': template.id,
            'template_name': template.name,
            'fields_count': template.fields.count()
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


@login_required
def get_autofill_data(request, application_id):
    """API endpoint to get auto-fill data for an application."""
    application = get_object_or_404(
        Application,
        id=application_id,
        student__user=request.user
    )
    
    if not application.form_template:
        return JsonResponse({
            'error': 'No form template associated with this application'
        }, status=400)
    
    filler = FormAutoFiller(application.student)
    fill_data = filler.get_fill_data(application.form_template)
    script = filler.generate_autofill_script(fill_data)
    
    # Log auto-fill
    ApplicationLog.objects.create(
        application=application,
        action='AUTOFILLED',
        details='Auto-fill data generated'
    )
    
    return JsonResponse({
        'status': 'success',
        'fill_data': fill_data,
        'autofill_script': script
    })


@login_required
@require_POST
def submit_application(request, application_id):
    """API endpoint to mark an application as submitted."""
    application = get_object_or_404(
        Application,
        id=application_id,
        student__user=request.user
    )
    
    confirmation_number = request.POST.get('confirmation_number', '')
    
    application.status = 'SUBMITTED'
    application.submitted_at = timezone.now()
    application.confirmation_number = confirmation_number
    application.save()
    
    # Update template usage stats
    if application.form_template:
        application.form_template.times_used += 1
        application.form_template.save()
    
    ApplicationLog.objects.create(
        application=application,
        action='SUBMITTED',
        details=f'Application submitted. Confirmation: {confirmation_number}'
    )
    
    return JsonResponse({
        'status': 'success',
        'application_id': application_id,
        'submitted_at': application.submitted_at.isoformat()
    })
