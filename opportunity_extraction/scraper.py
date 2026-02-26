"""
Web scraping module for extracting opportunities from Ivy League university websites.
"""
import hashlib
import requests
from bs4 import BeautifulSoup
from django.utils import timezone
from .models import University, Opportunity, ScrapingLog


class OpportunityScraper:
    """Scraper class for extracting opportunities from university websites."""
    
    def __init__(self, university):
        self.university = university
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape(self):
        """Main scraping method."""
        log = ScrapingLog.objects.create(
            university=self.university,
            status='STARTED'
        )
        
        try:
            opportunities = self._fetch_opportunities()
            result = self._process_opportunities(opportunities)
            
            log.status = 'SUCCESS'
            log.opportunities_found = result['opportunities_found']
            log.new_opportunities = result['new_opportunities']
            log.updated_opportunities = result['updated_opportunities']
            log.completed_at = timezone.now()
            log.save()
            
            self.university.last_scraped = timezone.now()
            self.university.save()
            
            return result
            
        except Exception as e:
            log.status = 'FAILED'
            log.error_message = str(e)
            log.completed_at = timezone.now()
            log.save()
            raise
    
    def _fetch_opportunities(self):
        """Fetch opportunities from the university website."""
        url = self.university.opportunities_url or self.university.website_url
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        selectors = self.university.scraping_selector
        
        opportunities = []
        
        # Use configured selectors or default patterns
        container_selector = selectors.get('container', '.opportunity, .listing, article')
        items = soup.select(container_selector)
        
        for item in items:
            opp_data = self._extract_opportunity_data(item, selectors)
            if opp_data:
                opportunities.append(opp_data)
        
        return opportunities
    
    def _extract_opportunity_data(self, element, selectors):
        """Extract opportunity data from an HTML element."""
        try:
            title_sel = selectors.get('title', 'h2, h3, .title')
            desc_sel = selectors.get('description', 'p, .description')
            link_sel = selectors.get('link', 'a')
            
            title_elem = element.select_one(title_sel)
            desc_elem = element.select_one(desc_sel)
            link_elem = element.select_one(link_sel)
            
            if not title_elem:
                return None
            
            return {
                'title': title_elem.get_text(strip=True),
                'description': desc_elem.get_text(strip=True) if desc_elem else '',
                'source_url': link_elem.get('href', '') if link_elem else '',
                'raw_html': str(element),
            }
        except Exception:
            return None
    
    def _process_opportunities(self, opportunities):
        """Process and save opportunities to the database."""
        result = {
            'opportunities_found': len(opportunities),
            'new_opportunities': 0,
            'updated_opportunities': 0,
        }
        
        for opp_data in opportunities:
            content_hash = self._generate_hash(opp_data)
            
            existing = Opportunity.objects.filter(
                university=self.university,
                content_hash=content_hash
            ).first()
            
            if existing:
                existing.last_seen = timezone.now()
                existing.is_active = True
                existing.save()
                result['updated_opportunities'] += 1
            else:
                Opportunity.objects.create(
                    university=self.university,
                    title=opp_data['title'],
                    description=opp_data['description'],
                    source_url=opp_data['source_url'],
                    raw_html=opp_data['raw_html'],
                    content_hash=content_hash,
                    is_new=True,
                )
                result['new_opportunities'] += 1
        
        return result
    
    def _generate_hash(self, data):
        """Generate a hash for change detection."""
        content = f"{data['title']}{data['description']}"
        return hashlib.sha256(content.encode()).hexdigest()


class ChangeDetector:
    """Utility class for detecting changes in opportunities."""
    
    @staticmethod
    def detect_changes(university):
        """Detect opportunities that have changed or been removed."""
        threshold = timezone.now() - timezone.timedelta(days=7)
        
        # Mark opportunities not seen recently as inactive
        stale_opportunities = Opportunity.objects.filter(
            university=university,
            last_seen__lt=threshold,
            is_active=True
        )
        
        stale_count = stale_opportunities.update(is_active=False)
        
        # Mark opportunities seen recently as not new
        Opportunity.objects.filter(
            university=university,
            is_new=True,
            created_at__lt=threshold
        ).update(is_new=False)
        
        return {'stale_opportunities': stale_count}
