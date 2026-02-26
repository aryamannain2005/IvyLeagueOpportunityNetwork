from django.contrib import admin
from .models import (
    InCoScore, ScoreHistory, Badge, EarnedBadge,
    LeaderboardEntry, ScoreParameter
)


@admin.register(InCoScore)
class InCoScoreAdmin(admin.ModelAdmin):
    list_display = (
        'student', 'total_score', 'global_rank', 'percentile',
        'academic_score', 'research_score', 'last_calculated'
    )
    list_filter = ('last_calculated',)
    search_fields = ('student__user__username', 'student__user__email')
    readonly_fields = (
        'total_score', 'academic_score', 'research_score',
        'extracurricular_score', 'leadership_score', 'community_score',
        'global_rank', 'percentile', 'score_breakdown', 'last_calculated'
    )
    
    fieldsets = (
        ('Student', {
            'fields': ('student',)
        }),
        ('Scores', {
            'fields': (
                'total_score', 'academic_score', 'research_score',
                'extracurricular_score', 'leadership_score', 'community_score'
            )
        }),
        ('Ranking', {
            'fields': ('global_rank', 'percentile')
        }),
        ('Details', {
            'fields': ('score_breakdown', 'badges', 'last_calculated'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ScoreHistory)
class ScoreHistoryAdmin(admin.ModelAdmin):
    list_display = (
        'incoscore', 'total_score', 'global_rank', 'recorded_at'
    )
    list_filter = ('recorded_at',)
    search_fields = ('incoscore__student__user__username',)
    readonly_fields = (
        'incoscore', 'total_score', 'academic_score', 'research_score',
        'extracurricular_score', 'leadership_score', 'community_score',
        'global_rank', 'recorded_at'
    )


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'badge_type', 'tier', 'points_value', 'is_active')
    list_filter = ('badge_type', 'tier', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(EarnedBadge)
class EarnedBadgeAdmin(admin.ModelAdmin):
    list_display = ('student', 'badge', 'earned_at', 'is_displayed')
    list_filter = ('badge', 'is_displayed', 'earned_at')
    search_fields = ('student__user__username', 'badge__name')


@admin.register(LeaderboardEntry)
class LeaderboardEntryAdmin(admin.ModelAdmin):
    list_display = ('leaderboard_type', 'category', 'rank', 'student', 'score', 'updated_at')
    list_filter = ('leaderboard_type', 'category')
    search_fields = ('student__user__username',)
    ordering = ('leaderboard_type', 'rank')


@admin.register(ScoreParameter)
class ScoreParameterAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'weight', 'max_points', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
