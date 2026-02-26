from django.contrib import admin
from .models import University, Opportunity, ScrapingLog


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    list_display = ('name', 'abbreviation', 'website_url', 'is_active', 'last_scraped')
    list_filter = ('is_active',)
    search_fields = ('name', 'abbreviation')


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ('title', 'university', 'opportunity_type', 'deadline', 'is_active', 'created_at')
    list_filter = ('university', 'opportunity_type', 'is_active')
    search_fields = ('title', 'description')
    date_hierarchy = 'deadline'


@admin.register(ScrapingLog)
class ScrapingLogAdmin(admin.ModelAdmin):
    list_display = ('university', 'status', 'opportunities_found', 'started_at', 'completed_at')
    list_filter = ('status', 'university')
    date_hierarchy = 'started_at'
