"""
Form detection and auto-fill module for application forms.
"""
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from .models import FormTemplate, FormField


class FormDetector:
    """Detects and analyzes application forms on web pages."""
    
    # Common field patterns for auto-detection
    FIELD_PATTERNS = {
        'first_name': ['first.?name', 'fname', 'given.?name'],
        'last_name': ['last.?name', 'lname', 'surname', 'family.?name'],
        'email': ['email', 'e-mail', 'mail'],
        'phone': ['phone', 'tel', 'mobile', 'cell'],
        'date_of_birth': ['dob', 'birth.?date', 'date.?of.?birth', 'birthday'],
        'institution': ['school', 'university', 'college', 'institution'],
        'major': ['major', 'field.?of.?study', 'concentration', 'discipline'],
        'gpa': ['gpa', 'grade.?point', 'grades'],
        'graduation_date': ['graduation', 'grad.?date', 'expected.?graduation'],
        'bio': ['bio', 'about', 'personal.?statement', 'essay', 'description'],
        'linkedin': ['linkedin'],
        'github': ['github'],
        'portfolio': ['portfolio', 'website', 'personal.?site'],
    }
    
    def __init__(self, url):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def detect_forms(self):
        """Detect all forms on the page."""
        try:
            response = self.session.get(self.url, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            forms = soup.find_all('form')
            detected_forms = []
            
            for form in forms:
                form_data = self._analyze_form(form)
                if form_data and form_data['fields']:
                    detected_forms.append(form_data)
            
            return detected_forms
            
        except Exception as e:
            return {'error': str(e)}
    
    def _analyze_form(self, form_element):
        """Analyze a single form element."""
        form_data = {
            'action': form_element.get('action', ''),
            'method': form_element.get('method', 'GET').upper(),
            'id': form_element.get('id', ''),
            'name': form_element.get('name', ''),
            'fields': []
        }
        
        # Find all input fields
        inputs = form_element.find_all(['input', 'select', 'textarea'])
        
        for input_elem in inputs:
            field_data = self._analyze_field(input_elem)
            if field_data:
                form_data['fields'].append(field_data)
        
        return form_data
    
    def _analyze_field(self, field_element):
        """Analyze a single form field."""
        tag_name = field_element.name
        field_type = field_element.get('type', 'text').lower()
        
        # Skip hidden and submit fields
        if field_type in ['hidden', 'submit', 'button', 'reset']:
            return None
        
        field_data = {
            'tag': tag_name,
            'type': self._map_field_type(tag_name, field_type),
            'name': field_element.get('name', ''),
            'id': field_element.get('id', ''),
            'required': field_element.has_attr('required'),
            'placeholder': field_element.get('placeholder', ''),
            'label': self._find_label(field_element),
            'options': [],
            'profile_mapping': 'custom',
        }
        
        # Get options for select fields
        if tag_name == 'select':
            options = field_element.find_all('option')
            field_data['options'] = [
                {'value': opt.get('value', ''), 'text': opt.get_text(strip=True)}
                for opt in options
            ]
        
        # Detect profile mapping
        field_data['profile_mapping'] = self._detect_mapping(field_data)
        
        return field_data
    
    def _map_field_type(self, tag_name, html_type):
        """Map HTML field type to our field type."""
        type_mapping = {
            'text': 'TEXT',
            'email': 'EMAIL',
            'tel': 'PHONE',
            'date': 'DATE',
            'number': 'NUMBER',
            'checkbox': 'CHECKBOX',
            'radio': 'RADIO',
            'file': 'FILE',
        }
        
        if tag_name == 'select':
            return 'SELECT'
        elif tag_name == 'textarea':
            return 'TEXTAREA'
        
        return type_mapping.get(html_type, 'TEXT')
    
    def _find_label(self, field_element):
        """Find the label for a form field."""
        field_id = field_element.get('id')
        
        if field_id:
            # Look for associated label
            label = field_element.find_parent().find('label', {'for': field_id})
            if label:
                return label.get_text(strip=True)
        
        # Look for parent label
        parent_label = field_element.find_parent('label')
        if parent_label:
            return parent_label.get_text(strip=True)
        
        # Use placeholder or name as fallback
        return field_element.get('placeholder', field_element.get('name', ''))
    
    def _detect_mapping(self, field_data):
        """Detect which profile field this form field maps to."""
        # Combine all text identifiers
        identifiers = ' '.join([
            field_data.get('name', ''),
            field_data.get('id', ''),
            field_data.get('label', ''),
            field_data.get('placeholder', ''),
        ]).lower()
        
        for mapping, patterns in self.FIELD_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, identifiers, re.IGNORECASE):
                    return mapping
        
        return 'custom'
    
    def save_template(self, form_data, name=None):
        """Save detected form as a template."""
        template = FormTemplate.objects.create(
            name=name or f"Form from {self.url[:50]}",
            source_url=self.url,
            detected_fields=[f for f in form_data['fields']],
        )
        
        for field_data in form_data['fields']:
            FormField.objects.create(
                template=template,
                field_name=field_data['name'],
                field_label=field_data['label'],
                field_type=field_data['type'],
                is_required=field_data['required'],
                profile_mapping=field_data['profile_mapping'],
                html_id=field_data['id'],
                html_name=field_data['name'],
                options=field_data.get('options', []),
            )
        
        return template


class FormAutoFiller:
    """Auto-fills application forms with student data."""
    
    def __init__(self, student_profile):
        self.student = student_profile
        self.user = student_profile.user
    
    def get_fill_data(self, form_template):
        """Get data to fill a form based on template mappings."""
        fill_data = {}
        
        for field in form_template.fields.all():
            value = self._get_field_value(field.profile_mapping)
            if value:
                fill_data[field.field_name] = {
                    'value': value,
                    'selector': field.css_selector or f"#{field.html_id}" if field.html_id else f"[name='{field.html_name}']",
                    'type': field.field_type,
                }
        
        return fill_data
    
    def _get_field_value(self, mapping):
        """Get value from student profile based on mapping."""
        mapping_functions = {
            'first_name': lambda: self.user.first_name,
            'last_name': lambda: self.user.last_name,
            'email': lambda: self.user.email,
            'phone': lambda: self.student.phone,
            'date_of_birth': lambda: self.student.date_of_birth.isoformat() if self.student.date_of_birth else '',
            'institution': lambda: self.student.current_institution,
            'major': lambda: self.student.major,
            'gpa': lambda: str(self.student.gpa) if self.student.gpa else '',
            'graduation_date': lambda: self.student.expected_graduation.isoformat() if self.student.expected_graduation else '',
            'bio': lambda: self.student.bio,
            'linkedin': lambda: self.student.linkedin_url,
            'github': lambda: self.student.github_url,
            'portfolio': lambda: self.student.portfolio_url,
        }
        
        func = mapping_functions.get(mapping)
        if func:
            try:
                return func()
            except Exception:
                return ''
        return ''
    
    def generate_autofill_script(self, fill_data):
        """Generate JavaScript for auto-filling the form."""
        script_lines = ['// Auto-fill script generated by IvyLeagueOpportunityNetwork']
        
        for field_name, data in fill_data.items():
            selector = data['selector']
            value = data['value'].replace("'", "\\'")
            field_type = data['type']
            
            if field_type in ['TEXT', 'EMAIL', 'PHONE', 'NUMBER', 'TEXTAREA']:
                script_lines.append(
                    f"document.querySelector('{selector}').value = '{value}';"
                )
            elif field_type == 'SELECT':
                script_lines.append(
                    f"document.querySelector('{selector}').value = '{value}';"
                )
            elif field_type == 'CHECKBOX':
                script_lines.append(
                    f"document.querySelector('{selector}').checked = {str(bool(value)).lower()};"
                )
        
        return '\n'.join(script_lines)
