from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .models import Category, DomainArea, ClassificationResult
from .classifier import OpportunityClassifier, classify_all_opportunities
from opportunity_extraction.models import Opportunity


class CategoryListView(ListView):
    """View to list all categories."""
    model = Category
    template_name = 'classification/category_list.html'
    context_object_name = 'categories'
    
    def get_queryset(self):
        return Category.objects.filter(is_active=True, parent__isnull=True)


class CategoryDetailView(DetailView):
    """View to display category details with related opportunities."""
    model = Category
    template_name = 'classification/category_detail.html'
    context_object_name = 'category'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['opportunities'] = Opportunity.objects.filter(
            classification__primary_category=self.object,
            is_active=True
        ).select_related('university')[:20]
        context['subcategories'] = self.object.subcategories.filter(is_active=True)
        return context


class DomainAreaListView(ListView):
    """View to list all domain areas."""
    model = DomainArea
    template_name = 'classification/domain_list.html'
    context_object_name = 'domains'


class ClassificationResultListView(ListView):
    """View to list classification results."""
    model = ClassificationResult
    template_name = 'classification/classification_list.html'
    context_object_name = 'classifications'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = ClassificationResult.objects.select_related(
            'opportunity', 'primary_category'
        )
        
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(primary_category__slug=category)
        
        # Filter by confidence
        min_confidence = self.request.GET.get('min_confidence')
        if min_confidence:
            queryset = queryset.filter(confidence_score__gte=float(min_confidence))
        
        return queryset


@require_POST
@login_required
def classify_opportunity(request, opportunity_id):
    """API endpoint to classify a single opportunity."""
    opportunity = get_object_or_404(Opportunity, id=opportunity_id)
    
    try:
        classifier = OpportunityClassifier()
        result = classifier.classify(opportunity)
        
        return JsonResponse({
            'status': 'success',
            'opportunity_id': opportunity_id,
            'category': result.primary_category.name if result.primary_category else None,
            'confidence': result.confidence_score,
            'keywords': result.extracted_keywords,
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


@require_POST
@login_required
def classify_all(request):
    """API endpoint to classify all unclassified opportunities."""
    try:
        result = classify_all_opportunities()
        return JsonResponse({
            'status': 'success',
            'classified_count': result['classified']
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


@require_POST
@login_required
def verify_classification(request, classification_id):
    """API endpoint to verify a classification result."""
    classification = get_object_or_404(ClassificationResult, id=classification_id)
    
    classification.is_verified = True
    classification.verified_by = request.user
    classification.save()
    
    return JsonResponse({
        'status': 'success',
        'classification_id': classification_id,
        'verified': True
    })


def classification_stats(request):
    """API endpoint to get classification statistics."""
    total = ClassificationResult.objects.count()
    verified = ClassificationResult.objects.filter(is_verified=True).count()
    
    category_stats = {}
    for category in Category.objects.filter(is_active=True):
        count = ClassificationResult.objects.filter(primary_category=category).count()
        if count > 0:
            category_stats[category.name] = count
    
    avg_confidence = ClassificationResult.objects.aggregate(
        avg=models.Avg('confidence_score')
    )['avg'] or 0
    
    return JsonResponse({
        'total_classifications': total,
        'verified_classifications': verified,
        'average_confidence': round(avg_confidence, 3),
        'category_distribution': category_stats,
    })
