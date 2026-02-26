from django.contrib import admin
from .models import (
    FormTemplate, FormField, Application,
    ApplicationDocument, ApplicationLog
)


class FormFieldInline(admin.TabularInline):
    model = FormField
    extra = 1


@admin.register(FormTemplate)
class FormTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'form_type', 'is_verified', 'success_rate', 'times_used', 'created_at')
    list_filter = ('form_type', 'is_verified')
    search_fields = ('name', 'source_url')
    inlines = [FormFieldInline]


@admin.register(FormField)
class FormFieldAdmin(admin.ModelAdmin):
    list_display = ('field_name', 'field_label', 'field_type', 'profile_mapping', 'is_required', 'template')
    list_filter = ('field_type', 'profile_mapping', 'is_required')
    search_fields = ('field_name', 'field_label')


class ApplicationLogInline(admin.TabularInline):
    model = ApplicationLog
    extra = 0
    readonly_fields = ('action', 'details', 'timestamp')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'opportunity', 'status', 'submitted_at', 'created_at')
    list_filter = ('status',)
    search_fields = ('student__user__username', 'opportunity__title')
    inlines = [ApplicationLogInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(ApplicationDocument)
class ApplicationDocumentAdmin(admin.ModelAdmin):
    list_display = ('name', 'student', 'document_type', 'is_default', 'uploaded_at')
    list_filter = ('document_type', 'is_default')
    search_fields = ('name', 'student__user__username')


@admin.register(ApplicationLog)
class ApplicationLogAdmin(admin.ModelAdmin):
    list_display = ('application', 'action', 'timestamp')
    list_filter = ('action',)
    readonly_fields = ('application', 'action', 'details', 'timestamp')
