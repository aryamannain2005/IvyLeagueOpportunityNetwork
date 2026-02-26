"""
InCoScore calculation engine for ranking student competencies.
"""
import math
from django.conf import settings
from django.db.models import Count, Avg
from django.utils import timezone
from .models import InCoScore, ScoreHistory, Badge, EarnedBadge, LeaderboardEntry, ScoreParameter


class InCoScoreCalculator:
    """Calculator for computing student InCoScores."""
    
    # Default weights if not configured in settings
    DEFAULT_WEIGHTS = {
        'academic': 0.30,
        'research': 0.25,
        'extracurricular': 0.20,
        'leadership': 0.15,
        'community_engagement': 0.10,
    }
    
    def __init__(self, student_profile):
        self.student = student_profile
        self.weights = getattr(settings, 'INCOSCORE_WEIGHTS', self.DEFAULT_WEIGHTS)
    
    def calculate(self, save=True):
        """Calculate the complete InCoScore for a student."""
        # Calculate component scores
        academic = self._calculate_academic_score()
        research = self._calculate_research_score()
        extracurricular = self._calculate_extracurricular_score()
        leadership = self._calculate_leadership_score()
        community = self._calculate_community_score()
        
        # Calculate weighted total
        total = (
            academic * self.weights.get('academic', 0.30) +
            research * self.weights.get('research', 0.25) +
            extracurricular * self.weights.get('extracurricular', 0.20) +
            leadership * self.weights.get('leadership', 0.15) +
            community * self.weights.get('community_engagement', 0.10)
        )
        
        # Build score breakdown
        breakdown = {
            'academic': {
                'score': academic,
                'weight': self.weights.get('academic', 0.30),
                'weighted_score': academic * self.weights.get('academic', 0.30),
                'details': self._get_academic_details(),
            },
            'research': {
                'score': research,
                'weight': self.weights.get('research', 0.25),
                'weighted_score': research * self.weights.get('research', 0.25),
                'details': self._get_research_details(),
            },
            'extracurricular': {
                'score': extracurricular,
                'weight': self.weights.get('extracurricular', 0.20),
                'weighted_score': extracurricular * self.weights.get('extracurricular', 0.20),
                'details': self._get_extracurricular_details(),
            },
            'leadership': {
                'score': leadership,
                'weight': self.weights.get('leadership', 0.15),
                'weighted_score': leadership * self.weights.get('leadership', 0.15),
                'details': self._get_leadership_details(),
            },
            'community': {
                'score': community,
                'weight': self.weights.get('community_engagement', 0.10),
                'weighted_score': community * self.weights.get('community_engagement', 0.10),
                'details': self._get_community_details(),
            },
        }
        
        result = {
            'total_score': round(total, 2),
            'academic_score': round(academic, 2),
            'research_score': round(research, 2),
            'extracurricular_score': round(extracurricular, 2),
            'leadership_score': round(leadership, 2),
            'community_score': round(community, 2),
            'breakdown': breakdown,
        }
        
        if save:
            self._save_score(result)
        
        return result
    
    def _calculate_academic_score(self):
        """Calculate academic component score."""
        score = 0.0
        
        # GPA contribution (up to 40 points)
        if self.student.gpa:
            gpa_score = (self.student.gpa / 4.0) * 40
            score += min(gpa_score, 40)
        
        # Education history contribution (up to 30 points)
        education_count = self.student.education_history.count()
        education_score = min(education_count * 10, 30)
        score += education_score
        
        # Skills contribution (up to 30 points)
        skills_count = self.student.skills.count()
        skills_score = min(skills_count * 3, 30)
        score += skills_score
        
        return min(score, 100)
    
    def _calculate_research_score(self):
        """Calculate research component score."""
        score = 0.0
        
        # Research experiences (up to 50 points)
        research_exp = self.student.experiences.filter(experience_type='RESEARCH').count()
        score += min(research_exp * 15, 50)
        
        # Projects (up to 30 points)
        projects = self.student.experiences.filter(experience_type='PROJECT').count()
        score += min(projects * 10, 30)
        
        # Achievements related to research (up to 20 points)
        achievements = self.student.achievements.count()
        score += min(achievements * 5, 20)
        
        return min(score, 100)
    
    def _calculate_extracurricular_score(self):
        """Calculate extracurricular component score."""
        score = 0.0
        
        # Volunteer experiences (up to 40 points)
        volunteer = self.student.experiences.filter(experience_type='VOLUNTEER').count()
        score += min(volunteer * 15, 40)
        
        # All non-work experiences (up to 40 points)
        other_exp = self.student.experiences.exclude(
            experience_type__in=['WORK', 'INTERNSHIP']
        ).count()
        score += min(other_exp * 8, 40)
        
        # Achievements (up to 20 points)
        achievements = self.student.achievements.count()
        score += min(achievements * 4, 20)
        
        return min(score, 100)
    
    def _calculate_leadership_score(self):
        """Calculate leadership component score."""
        score = 0.0
        
        # Leadership keywords in experience titles/descriptions
        leadership_keywords = ['lead', 'president', 'captain', 'director', 'head', 'chief', 'founder', 'chair']
        
        for exp in self.student.experiences.all():
            title_lower = exp.title.lower()
            desc_lower = exp.description.lower()
            
            for keyword in leadership_keywords:
                if keyword in title_lower or keyword in desc_lower:
                    score += 20
                    break
        
        # Cap at 100
        return min(score, 100)
    
    def _calculate_community_score(self):
        """Calculate community engagement score based on platform activity."""
        score = 0.0
        user = self.student.user
        
        # Posts created (up to 30 points)
        try:
            from community.models import Post, Comment, Like
            posts = Post.objects.filter(author=user).count()
            score += min(posts * 5, 30)
            
            # Comments made (up to 25 points)
            comments = Comment.objects.filter(author=user).count()
            score += min(comments * 2, 25)
            
            # Likes received (up to 25 points)
            likes_received = Like.objects.filter(post__author=user).count()
            score += min(likes_received * 1, 25)
            
            # Group memberships (up to 20 points)
            from community.models import Group
            groups = user.joined_groups.count()
            score += min(groups * 5, 20)
        except Exception:
            pass
        
        return min(score, 100)
    
    def _get_academic_details(self):
        """Get detailed breakdown for academic score."""
        return {
            'gpa': self.student.gpa,
            'education_count': self.student.education_history.count(),
            'skills_count': self.student.skills.count(),
        }
    
    def _get_research_details(self):
        """Get detailed breakdown for research score."""
        return {
            'research_experiences': self.student.experiences.filter(experience_type='RESEARCH').count(),
            'projects': self.student.experiences.filter(experience_type='PROJECT').count(),
            'achievements': self.student.achievements.count(),
        }
    
    def _get_extracurricular_details(self):
        """Get detailed breakdown for extracurricular score."""
        return {
            'volunteer_experiences': self.student.experiences.filter(experience_type='VOLUNTEER').count(),
            'total_activities': self.student.experiences.count(),
        }
    
    def _get_leadership_details(self):
        """Get detailed breakdown for leadership score."""
        return {
            'leadership_roles': self.student.experiences.filter(
                title__icontains='lead'
            ).count(),
        }
    
    def _get_community_details(self):
        """Get detailed breakdown for community score."""
        try:
            from community.models import Post, Comment
            return {
                'posts': Post.objects.filter(author=self.student.user).count(),
                'comments': Comment.objects.filter(author=self.student.user).count(),
            }
        except Exception:
            return {}
    
    def _save_score(self, result):
        """Save the calculated score to the database."""
        incoscore, created = InCoScore.objects.update_or_create(
            student=self.student,
            defaults={
                'total_score': result['total_score'],
                'academic_score': result['academic_score'],
                'research_score': result['research_score'],
                'extracurricular_score': result['extracurricular_score'],
                'leadership_score': result['leadership_score'],
                'community_score': result['community_score'],
                'score_breakdown': result['breakdown'],
            }
        )
        
        # Save to history
        ScoreHistory.objects.create(
            incoscore=incoscore,
            total_score=result['total_score'],
            academic_score=result['academic_score'],
            research_score=result['research_score'],
            extracurricular_score=result['extracurricular_score'],
            leadership_score=result['leadership_score'],
            community_score=result['community_score'],
        )
        
        # Check for badges
        self._check_badges(incoscore)
        
        return incoscore
    
    def _check_badges(self, incoscore):
        """Check and award badges based on score."""
        badges_to_check = Badge.objects.filter(is_active=True)
        
        for badge in badges_to_check:
            if self._meets_badge_criteria(badge, incoscore):
                EarnedBadge.objects.get_or_create(
                    student=self.student,
                    badge=badge
                )
    
    def _meets_badge_criteria(self, badge, incoscore):
        """Check if student meets badge criteria."""
        criteria = badge.requirement_criteria
        
        if not criteria:
            return False
        
        # Check score thresholds
        if 'min_total_score' in criteria:
            if incoscore.total_score < criteria['min_total_score']:
                return False
        
        if 'min_academic_score' in criteria:
            if incoscore.academic_score < criteria['min_academic_score']:
                return False
        
        if 'min_research_score' in criteria:
            if incoscore.research_score < criteria['min_research_score']:
                return False
        
        return True


class LeaderboardManager:
    """Manager for generating and updating leaderboards."""
    
    @staticmethod
    def update_global_leaderboard():
        """Update the global leaderboard."""
        # Clear existing global entries
        LeaderboardEntry.objects.filter(leaderboard_type='GLOBAL').delete()
        
        # Get all scores ordered by total
        scores = InCoScore.objects.select_related('student').order_by('-total_score')
        
        entries = []
        for rank, score in enumerate(scores, 1):
            entries.append(LeaderboardEntry(
                leaderboard_type='GLOBAL',
                student=score.student,
                rank=rank,
                score=score.total_score
            ))
            
            # Update rank on InCoScore
            score.global_rank = rank
            score.percentile = ((scores.count() - rank) / scores.count()) * 100 if scores.count() > 0 else 0
            score.save(update_fields=['global_rank', 'percentile'])
        
        LeaderboardEntry.objects.bulk_create(entries)
        
        return len(entries)
    
    @staticmethod
    def get_leaderboard(leaderboard_type='GLOBAL', category='', limit=100):
        """Get leaderboard entries."""
        queryset = LeaderboardEntry.objects.filter(
            leaderboard_type=leaderboard_type
        ).select_related('student', 'student__user')
        
        if category:
            queryset = queryset.filter(category=category)
        
        return queryset[:limit]
    
    @staticmethod
    def get_student_rank(student_profile):
        """Get a student's rank information."""
        try:
            incoscore = student_profile.incoscore
            return {
                'global_rank': incoscore.global_rank,
                'total_score': incoscore.total_score,
                'percentile': incoscore.percentile,
            }
        except InCoScore.DoesNotExist:
            return None


def calculate_all_scores():
    """Calculate InCoScores for all students."""
    from student_profile.models import StudentProfile
    
    profiles = StudentProfile.objects.all()
    calculated = 0
    
    for profile in profiles:
        calculator = InCoScoreCalculator(profile)
        calculator.calculate(save=True)
        calculated += 1
    
    # Update leaderboard
    LeaderboardManager.update_global_leaderboard()
    
    return {'calculated': calculated}
