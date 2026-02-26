"""
Personalized opportunity recommendation engine for students.
"""
from django.db.models import Q, Count
from django.utils import timezone
from opportunity_extraction.models import Opportunity
from classification.models import ClassificationResult


class RecommendationEngine:
    """Engine for generating personalized opportunity recommendations."""
    
    def __init__(self, student_profile):
        self.student = student_profile
        self.weights = {
            'category_match': 0.3,
            'domain_match': 0.25,
            'university_match': 0.2,
            'skill_match': 0.15,
            'recency': 0.1,
        }
    
    def get_recommendations(self, limit=20):
        """Get personalized opportunity recommendations."""
        opportunities = Opportunity.objects.filter(
            is_active=True
        ).select_related('university').prefetch_related('classification')
        
        # Filter by deadline (only upcoming)
        opportunities = opportunities.filter(
            Q(deadline__isnull=True) | Q(deadline__gte=timezone.now())
        )
        
        # Score and rank opportunities
        scored_opportunities = []
        for opp in opportunities:
            score = self._calculate_score(opp)
            scored_opportunities.append((opp, score))
        
        # Sort by score descending
        scored_opportunities.sort(key=lambda x: x[1], reverse=True)
        
        # Return top recommendations
        return [
            {
                'opportunity': opp,
                'score': score,
                'match_reasons': self._get_match_reasons(opp)
            }
            for opp, score in scored_opportunities[:limit]
        ]
    
    def _calculate_score(self, opportunity):
        """Calculate relevance score for an opportunity."""
        score = 0.0
        
        # Category match
        category_score = self._calculate_category_score(opportunity)
        score += category_score * self.weights['category_match']
        
        # Domain match
        domain_score = self._calculate_domain_score(opportunity)
        score += domain_score * self.weights['domain_match']
        
        # University preference match
        university_score = self._calculate_university_score(opportunity)
        score += university_score * self.weights['university_match']
        
        # Skill match
        skill_score = self._calculate_skill_score(opportunity)
        score += skill_score * self.weights['skill_match']
        
        # Recency bonus
        recency_score = self._calculate_recency_score(opportunity)
        score += recency_score * self.weights['recency']
        
        return round(score, 3)
    
    def _calculate_category_score(self, opportunity):
        """Calculate score based on category preferences."""
        try:
            classification = opportunity.classification
            if classification and classification.primary_category:
                if classification.primary_category in self.student.interested_categories.all():
                    return 1.0
                # Check secondary categories
                secondary_match = classification.secondary_categories.filter(
                    id__in=self.student.interested_categories.values_list('id', flat=True)
                ).exists()
                if secondary_match:
                    return 0.5
        except ClassificationResult.DoesNotExist:
            pass
        return 0.0
    
    def _calculate_domain_score(self, opportunity):
        """Calculate score based on domain preferences."""
        try:
            classification = opportunity.classification
            if classification:
                student_domains = set(self.student.interested_domains.values_list('id', flat=True))
                opp_domains = set(classification.domain_areas.values_list('id', flat=True))
                if student_domains and opp_domains:
                    overlap = len(student_domains & opp_domains)
                    return overlap / max(len(student_domains), 1)
        except ClassificationResult.DoesNotExist:
            pass
        return 0.0
    
    def _calculate_university_score(self, opportunity):
        """Calculate score based on university preferences."""
        preferred = self.student.preferred_universities
        if preferred and opportunity.university.abbreviation in preferred:
            return 1.0
        return 0.0
    
    def _calculate_skill_score(self, opportunity):
        """Calculate score based on skill match."""
        try:
            classification = opportunity.classification
            if classification and classification.extracted_keywords:
                student_skills = set(
                    skill.skill.name.lower()
                    for skill in self.student.skills.all()
                )
                opp_keywords = set(
                    kw.lower() for kw in classification.extracted_keywords
                )
                if student_skills and opp_keywords:
                    overlap = len(student_skills & opp_keywords)
                    return min(overlap / 3, 1.0)  # Cap at 1.0
        except ClassificationResult.DoesNotExist:
            pass
        return 0.0
    
    def _calculate_recency_score(self, opportunity):
        """Calculate score based on how recently the opportunity was posted."""
        days_old = (timezone.now() - opportunity.created_at).days
        if days_old <= 1:
            return 1.0
        elif days_old <= 7:
            return 0.8
        elif days_old <= 14:
            return 0.5
        elif days_old <= 30:
            return 0.3
        return 0.1
    
    def _get_match_reasons(self, opportunity):
        """Get human-readable reasons for the match."""
        reasons = []
        
        # Check category match
        try:
            classification = opportunity.classification
            if classification and classification.primary_category:
                if classification.primary_category in self.student.interested_categories.all():
                    reasons.append(f"Matches your interest in {classification.primary_category.name}")
        except ClassificationResult.DoesNotExist:
            pass
        
        # Check university preference
        if opportunity.university.abbreviation in self.student.preferred_universities:
            reasons.append(f"From your preferred university: {opportunity.university.name}")
        
        # Check if new
        if opportunity.is_new:
            reasons.append("Recently posted opportunity")
        
        return reasons


def get_personalized_feed(student_profile, page=1, per_page=10):
    """Get a paginated personalized feed for a student."""
    engine = RecommendationEngine(student_profile)
    all_recommendations = engine.get_recommendations(limit=100)
    
    start = (page - 1) * per_page
    end = start + per_page
    
    return {
        'recommendations': all_recommendations[start:end],
        'total': len(all_recommendations),
        'page': page,
        'per_page': per_page,
        'has_more': end < len(all_recommendations),
    }


def get_similar_opportunities(opportunity, limit=5):
    """Get opportunities similar to a given opportunity."""
    similar = Opportunity.objects.filter(
        is_active=True,
        university=opportunity.university
    ).exclude(id=opportunity.id)
    
    # Try to match by type
    similar = similar.filter(opportunity_type=opportunity.opportunity_type)
    
    return similar[:limit]
