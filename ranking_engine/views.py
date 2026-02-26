from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import InCoScore, ScoreHistory, Badge, EarnedBadge, LeaderboardEntry
from .scoring import InCoScoreCalculator, LeaderboardManager, calculate_all_scores
from student_profile.models import StudentProfile


class LeaderboardView(ListView):
    """View to display the global leaderboard."""
    model = LeaderboardEntry
    template_name = 'ranking_engine/leaderboard.html'
    context_object_name = 'entries'
    paginate_by = 50
    
    def get_queryset(self):
        leaderboard_type = self.request.GET.get('type', 'GLOBAL')
        category = self.request.GET.get('category', '')
        
        return LeaderboardManager.get_leaderboard(
            leaderboard_type=leaderboard_type,
            category=category,
            limit=500
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['leaderboard_types'] = LeaderboardEntry.LEADERBOARD_TYPES
        context['current_type'] = self.request.GET.get('type', 'GLOBAL')
        
        # Get current user's rank if authenticated
        if self.request.user.is_authenticated:
            try:
                profile = self.request.user.student_profile
                context['user_rank'] = LeaderboardManager.get_student_rank(profile)
            except StudentProfile.DoesNotExist:
                context['user_rank'] = None
        
        return context


class MyScoreView(LoginRequiredMixin, TemplateView):
    """View to display the current user's InCoScore."""
    template_name = 'ranking_engine/my_score.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        try:
            profile = self.request.user.student_profile
            try:
                incoscore = profile.incoscore
                context['incoscore'] = incoscore
                context['history'] = incoscore.history.all()[:10]
            except InCoScore.DoesNotExist:
                context['incoscore'] = None
            
            context['earned_badges'] = profile.earned_badges.select_related('badge')[:10]
            context['profile'] = profile
        except StudentProfile.DoesNotExist:
            context['profile'] = None
        
        return context


class ScoreDetailView(LoginRequiredMixin, DetailView):
    """View to display detailed score breakdown."""
    model = InCoScore
    template_name = 'ranking_engine/score_detail.html'
    context_object_name = 'incoscore'
    
    def get_object(self):
        return get_object_or_404(
            InCoScore,
            student__user=self.request.user
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['breakdown'] = self.object.score_breakdown
        context['history'] = self.object.history.all()[:20]
        return context


class BadgeListView(ListView):
    """View to list all available badges."""
    model = Badge
    template_name = 'ranking_engine/badge_list.html'
    context_object_name = 'badges'
    
    def get_queryset(self):
        queryset = Badge.objects.filter(is_active=True)
        
        badge_type = self.request.GET.get('type')
        if badge_type:
            queryset = queryset.filter(badge_type=badge_type)
        
        tier = self.request.GET.get('tier')
        if tier:
            queryset = queryset.filter(tier=tier)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['badge_types'] = Badge.BADGE_TYPES
        context['badge_tiers'] = Badge.BADGE_TIERS
        
        if self.request.user.is_authenticated:
            try:
                profile = self.request.user.student_profile
                earned_ids = profile.earned_badges.values_list('badge_id', flat=True)
                context['earned_badge_ids'] = list(earned_ids)
            except StudentProfile.DoesNotExist:
                context['earned_badge_ids'] = []
        
        return context


class BadgeDetailView(DetailView):
    """View to display badge details."""
    model = Badge
    template_name = 'ranking_engine/badge_detail.html'
    context_object_name = 'badge'
    slug_url_kwarg = 'slug'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['earners'] = self.object.earners.select_related(
            'student', 'student__user'
        ).order_by('-earned_at')[:20]
        context['earner_count'] = self.object.earners.count()
        return context


class ScoreHistoryView(LoginRequiredMixin, ListView):
    """View to display score history."""
    model = ScoreHistory
    template_name = 'ranking_engine/score_history.html'
    context_object_name = 'history'
    paginate_by = 20
    
    def get_queryset(self):
        try:
            incoscore = self.request.user.student_profile.incoscore
            return incoscore.history.all()
        except (StudentProfile.DoesNotExist, InCoScore.DoesNotExist):
            return ScoreHistory.objects.none()


# API Endpoints

@login_required
@require_POST
def calculate_my_score(request):
    """API endpoint to calculate/recalculate user's InCoScore."""
    try:
        profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        return JsonResponse({
            'error': 'Student profile not found'
        }, status=404)
    
    calculator = InCoScoreCalculator(profile)
    result = calculator.calculate(save=True)
    
    return JsonResponse({
        'status': 'success',
        'total_score': result['total_score'],
        'academic_score': result['academic_score'],
        'research_score': result['research_score'],
        'extracurricular_score': result['extracurricular_score'],
        'leadership_score': result['leadership_score'],
        'community_score': result['community_score'],
    })


@login_required
def get_my_rank(request):
    """API endpoint to get user's current rank."""
    try:
        profile = request.user.student_profile
        rank_info = LeaderboardManager.get_student_rank(profile)
        
        if rank_info:
            return JsonResponse({
                'status': 'success',
                **rank_info
            })
        else:
            return JsonResponse({
                'status': 'not_ranked',
                'message': 'Score not yet calculated'
            })
    except StudentProfile.DoesNotExist:
        return JsonResponse({
            'error': 'Student profile not found'
        }, status=404)


@login_required
def get_score_breakdown(request):
    """API endpoint to get detailed score breakdown."""
    try:
        incoscore = request.user.student_profile.incoscore
        return JsonResponse({
            'status': 'success',
            'total_score': incoscore.total_score,
            'breakdown': incoscore.score_breakdown,
            'last_calculated': incoscore.last_calculated.isoformat(),
        })
    except (StudentProfile.DoesNotExist, InCoScore.DoesNotExist):
        return JsonResponse({
            'error': 'Score not found'
        }, status=404)


@login_required
def get_my_badges(request):
    """API endpoint to get user's earned badges."""
    try:
        profile = request.user.student_profile
        earned = profile.earned_badges.select_related('badge')
        
        return JsonResponse({
            'status': 'success',
            'badges': [
                {
                    'id': eb.badge.id,
                    'name': eb.badge.name,
                    'tier': eb.badge.tier,
                    'type': eb.badge.badge_type,
                    'points': eb.badge.points_value,
                    'earned_at': eb.earned_at.isoformat(),
                }
                for eb in earned
            ],
            'total_badges': earned.count(),
        })
    except StudentProfile.DoesNotExist:
        return JsonResponse({
            'error': 'Student profile not found'
        }, status=404)


def get_leaderboard_api(request):
    """API endpoint to get leaderboard data."""
    leaderboard_type = request.GET.get('type', 'GLOBAL')
    category = request.GET.get('category', '')
    limit = min(int(request.GET.get('limit', 50)), 100)
    
    entries = LeaderboardManager.get_leaderboard(
        leaderboard_type=leaderboard_type,
        category=category,
        limit=limit
    )
    
    return JsonResponse({
        'status': 'success',
        'leaderboard_type': leaderboard_type,
        'entries': [
            {
                'rank': entry.rank,
                'username': entry.student.user.username,
                'score': entry.score,
            }
            for entry in entries
        ],
        'total_entries': entries.count(),
    })


@login_required
def compare_scores(request, user_id):
    """API endpoint to compare scores with another user."""
    try:
        my_profile = request.user.student_profile
        my_score = my_profile.incoscore
    except (StudentProfile.DoesNotExist, InCoScore.DoesNotExist):
        return JsonResponse({'error': 'Your score not found'}, status=404)
    
    try:
        other_profile = StudentProfile.objects.get(user_id=user_id)
        other_score = other_profile.incoscore
    except (StudentProfile.DoesNotExist, InCoScore.DoesNotExist):
        return JsonResponse({'error': 'Other user score not found'}, status=404)
    
    return JsonResponse({
        'status': 'success',
        'my_score': {
            'total': my_score.total_score,
            'academic': my_score.academic_score,
            'research': my_score.research_score,
            'extracurricular': my_score.extracurricular_score,
            'leadership': my_score.leadership_score,
            'community': my_score.community_score,
            'rank': my_score.global_rank,
        },
        'other_score': {
            'username': other_profile.user.username,
            'total': other_score.total_score,
            'academic': other_score.academic_score,
            'research': other_score.research_score,
            'extracurricular': other_score.extracurricular_score,
            'leadership': other_score.leadership_score,
            'community': other_score.community_score,
            'rank': other_score.global_rank,
        },
    })
