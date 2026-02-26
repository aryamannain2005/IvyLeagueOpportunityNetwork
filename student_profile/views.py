from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import DetailView, UpdateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import (
    StudentProfile, Skill, StudentSkill, Education,
    Experience, Achievement, SavedOpportunity
)
from .recommendations import RecommendationEngine, get_personalized_feed
from opportunity_extraction.models import Opportunity


class ProfileDetailView(LoginRequiredMixin, DetailView):
    """View to display student profile."""
    model = StudentProfile
    template_name = 'student_profile/profile_detail.html'
    context_object_name = 'profile'
    
    def get_object(self):
        return get_object_or_404(StudentProfile, user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['completion'] = self.object.calculate_profile_completion()
        context['skills'] = self.object.skills.select_related('skill')[:10]
        context['education'] = self.object.education_history.all()[:5]
        context['experiences'] = self.object.experiences.all()[:5]
        context['achievements'] = self.object.achievements.all()[:5]
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """View to update student profile."""
    model = StudentProfile
    template_name = 'student_profile/profile_edit.html'
    fields = [
        'bio', 'profile_picture', 'date_of_birth', 'phone',
        'education_level', 'current_institution', 'major', 'minor',
        'gpa', 'expected_graduation', 'linkedin_url', 'github_url',
        'portfolio_url', 'email_notifications', 'push_notifications',
        'notification_frequency'
    ]
    
    def get_object(self):
        profile, created = StudentProfile.objects.get_or_create(user=self.request.user)
        return profile
    
    def get_success_url(self):
        return '/profile/'


class PersonalizedFeedView(LoginRequiredMixin, ListView):
    """View to display personalized opportunity feed."""
    template_name = 'student_profile/personalized_feed.html'
    context_object_name = 'recommendations'
    paginate_by = 10
    
    def get_queryset(self):
        profile = get_object_or_404(StudentProfile, user=self.request.user)
        engine = RecommendationEngine(profile)
        recommendations = engine.get_recommendations(limit=50)
        return recommendations
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.request.user.student_profile
        return context


class SavedOpportunitiesView(LoginRequiredMixin, ListView):
    """View to display saved opportunities."""
    model = SavedOpportunity
    template_name = 'student_profile/saved_opportunities.html'
    context_object_name = 'saved_opportunities'
    paginate_by = 20
    
    def get_queryset(self):
        return SavedOpportunity.objects.filter(
            student__user=self.request.user
        ).select_related('opportunity', 'opportunity__university')


class SkillListView(ListView):
    """View to list all available skills."""
    model = Skill
    template_name = 'student_profile/skill_list.html'
    context_object_name = 'skills'
    
    def get_queryset(self):
        queryset = Skill.objects.all()
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return queryset


@login_required
@require_POST
def save_opportunity(request, opportunity_id):
    """API endpoint to save an opportunity."""
    opportunity = get_object_or_404(Opportunity, id=opportunity_id)
    profile = get_object_or_404(StudentProfile, user=request.user)
    
    saved, created = SavedOpportunity.objects.get_or_create(
        student=profile,
        opportunity=opportunity
    )
    
    return JsonResponse({
        'status': 'success',
        'saved': True,
        'created': created,
        'opportunity_id': opportunity_id
    })


@login_required
@require_POST
def unsave_opportunity(request, opportunity_id):
    """API endpoint to unsave an opportunity."""
    profile = get_object_or_404(StudentProfile, user=request.user)
    
    deleted, _ = SavedOpportunity.objects.filter(
        student=profile,
        opportunity_id=opportunity_id
    ).delete()
    
    return JsonResponse({
        'status': 'success',
        'removed': deleted > 0,
        'opportunity_id': opportunity_id
    })


@login_required
@require_POST
def add_skill(request):
    """API endpoint to add a skill to profile."""
    profile = get_object_or_404(StudentProfile, user=request.user)
    skill_id = request.POST.get('skill_id')
    proficiency = request.POST.get('proficiency', 1)
    
    skill = get_object_or_404(Skill, id=skill_id)
    
    student_skill, created = StudentSkill.objects.get_or_create(
        student=profile,
        skill=skill,
        defaults={'proficiency': proficiency}
    )
    
    if not created:
        student_skill.proficiency = proficiency
        student_skill.save()
    
    return JsonResponse({
        'status': 'success',
        'skill': skill.name,
        'proficiency': student_skill.proficiency,
        'created': created
    })


@login_required
def get_feed_api(request):
    """API endpoint to get personalized feed."""
    profile = get_object_or_404(StudentProfile, user=request.user)
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 10))
    
    feed = get_personalized_feed(profile, page=page, per_page=per_page)
    
    return JsonResponse({
        'recommendations': [
            {
                'id': r['opportunity'].id,
                'title': r['opportunity'].title,
                'university': r['opportunity'].university.name,
                'score': r['score'],
                'match_reasons': r['match_reasons'],
            }
            for r in feed['recommendations']
        ],
        'total': feed['total'],
        'page': feed['page'],
        'has_more': feed['has_more'],
    })
