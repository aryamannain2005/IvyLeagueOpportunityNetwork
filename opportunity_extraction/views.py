from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from django.http import JsonResponse
from django.utils import timezone
from .models import University, Opportunity, ScrapingLog
from .scraper import OpportunityScraper


class OpportunityListView(ListView):
    """View to list all opportunities with filtering."""
    model = Opportunity
    template_name = 'opportunity_extraction/opportunity_list.html'
    context_object_name = 'opportunities'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Opportunity.objects.filter(is_active=True)
        
        # Filter by university
        university = self.request.GET.get('university')
        if university:
            queryset = queryset.filter(university__abbreviation=university)
        
        # Filter by type
        opp_type = self.request.GET.get('type')
        if opp_type:
            queryset = queryset.filter(opportunity_type=opp_type)
        
        # Filter by deadline
        upcoming = self.request.GET.get('upcoming')
        if upcoming:
            queryset = queryset.filter(deadline__gte=timezone.now())
        
        return queryset.select_related('university')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['universities'] = University.objects.filter(is_active=True)
        context['opportunity_types'] = Opportunity.OPPORTUNITY_TYPES
        return context


class OpportunityDetailView(DetailView):
    """View to display opportunity details."""
    model = Opportunity
    template_name = 'opportunity_extraction/opportunity_detail.html'
    context_object_name = 'opportunity'


class UniversityListView(ListView):
    """View to list all universities."""
    model = University
    template_name = 'opportunity_extraction/university_list.html'
    context_object_name = 'universities'
    
    def get_queryset(self):
        return University.objects.filter(is_active=True)


def trigger_scraping(request, university_id):
    """API endpoint to trigger scraping for a specific university."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    university = get_object_or_404(University, id=university_id)
    
    try:
        scraper = OpportunityScraper(university)
        result = scraper.scrape()
        return JsonResponse({
            'status': 'success',
            'university': university.name,
            'opportunities_found': result.get('opportunities_found', 0),
            'new_opportunities': result.get('new_opportunities', 0),
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


def scraping_status(request):
    """API endpoint to get scraping status for all universities."""
    universities = University.objects.filter(is_active=True)
    status_data = []
    
    for uni in universities:
        last_log = uni.scraping_logs.first()
        status_data.append({
            'university': uni.name,
            'abbreviation': uni.abbreviation,
            'last_scraped': uni.last_scraped.isoformat() if uni.last_scraped else None,
            'last_status': last_log.status if last_log else None,
            'opportunities_count': uni.opportunities.filter(is_active=True).count(),
        })
    
    return JsonResponse({'universities': status_data})
