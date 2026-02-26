from django.contrib import admin
from .models import Category, DomainArea, ClassificationResult, TrainingData


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'parent', 'is_active', 'created_at')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(DomainArea)
class DomainAreaAdmin(admin.ModelAdmin):
    list_display = ('name', 'domain_type')
    list_filter = ('domain_type',)
    search_fields = ('name', 'description')


@admin.register(ClassificationResult)
class ClassificationResultAdmin(admin.ModelAdmin):
    list_display = ('opportunity', 'primary_category', 'confidence_score', 'is_verified', 'created_at')
    list_filter = ('primary_category', 'is_verified', 'domain_areas')
    search_fields = ('opportunity__title',)
    readonly_fields = ('confidence_score', 'category_scores', 'extracted_keywords', 'processing_time')


@admin.register(TrainingData)
class TrainingDataAdmin(admin.ModelAdmin):
    list_display = ('text_preview', 'category', 'domain_area', 'is_validated', 'created_at')
    list_filter = ('category', 'domain_area', 'is_validated')
    search_fields = ('text',)
    
    def text_preview(self, obj):
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Text'
