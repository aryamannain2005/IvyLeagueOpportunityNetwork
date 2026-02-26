from django.contrib import admin
from .models import (
    StudentProfile, Skill, StudentSkill, Education,
    Experience, Achievement, SavedOpportunity
)


class StudentSkillInline(admin.TabularInline):
    model = StudentSkill
    extra = 1


class EducationInline(admin.TabularInline):
    model = Education
    extra = 1


class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 1


class AchievementInline(admin.TabularInline):
    model = Achievement
    extra = 1


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'education_level', 'current_institution', 'is_profile_complete', 'created_at')
    list_filter = ('education_level', 'is_profile_complete')
    search_fields = ('user__username', 'user__email', 'current_institution', 'major')
    inlines = [StudentSkillInline, EducationInline, ExperienceInline, AchievementInline]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)
    search_fields = ('name',)


@admin.register(StudentSkill)
class StudentSkillAdmin(admin.ModelAdmin):
    list_display = ('student', 'skill', 'proficiency', 'years_experience', 'is_verified')
    list_filter = ('proficiency', 'is_verified')


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ('student', 'institution', 'degree', 'field_of_study', 'is_current')
    list_filter = ('is_current',)
    search_fields = ('institution', 'degree', 'field_of_study')


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ('student', 'title', 'organization', 'experience_type', 'is_current')
    list_filter = ('experience_type', 'is_current')
    search_fields = ('title', 'organization')


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('student', 'title', 'issuer', 'date_received')
    search_fields = ('title', 'issuer')


@admin.register(SavedOpportunity)
class SavedOpportunityAdmin(admin.ModelAdmin):
    list_display = ('student', 'opportunity', 'is_interested', 'saved_at')
    list_filter = ('is_interested',)
