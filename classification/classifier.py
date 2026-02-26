"""
NLP-based classification module for categorizing opportunities.
"""
import re
import time
from collections import Counter

try:
    import nltk
    from nltk.tokenize import word_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

from django.conf import settings
from .models import Category, DomainArea, ClassificationResult, TrainingData


class TextPreprocessor:
    """Preprocessor for cleaning and normalizing text."""
    
    def __init__(self):
        if NLTK_AVAILABLE:
            try:
                self.stop_words = set(stopwords.words('english'))
                self.lemmatizer = WordNetLemmatizer()
            except LookupError:
                nltk.download('stopwords')
                nltk.download('punkt')
                nltk.download('wordnet')
                self.stop_words = set(stopwords.words('english'))
                self.lemmatizer = WordNetLemmatizer()
        else:
            self.stop_words = set()
            self.lemmatizer = None
    
    def preprocess(self, text):
        """Clean and preprocess text."""
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs
        text = re.sub(r'http\S+|www\S+', '', text)
        
        # Remove special characters and digits
        text = re.sub(r'[^a-zA-Z\s]', '', text)
        
        # Tokenize
        if NLTK_AVAILABLE:
            tokens = word_tokenize(text)
            # Remove stopwords and lemmatize
            tokens = [
                self.lemmatizer.lemmatize(token)
                for token in tokens
                if token not in self.stop_words and len(token) > 2
            ]
        else:
            tokens = text.split()
            tokens = [t for t in tokens if len(t) > 2]
        
        return ' '.join(tokens)
    
    def extract_keywords(self, text, top_n=10):
        """Extract top keywords from text."""
        processed = self.preprocess(text)
        words = processed.split()
        word_freq = Counter(words)
        return [word for word, _ in word_freq.most_common(top_n)]


class OpportunityClassifier:
    """Machine learning classifier for opportunities."""
    
    MODEL_VERSION = '1.0.0'
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
        self.model = None
        self.categories = None
        self._load_or_create_model()
    
    def _load_or_create_model(self):
        """Load existing model or create a new one."""
        model_path = getattr(settings, 'NLP_MODEL_PATH', None)
        
        if model_path and SKLEARN_AVAILABLE:
            try:
                self.model = joblib.load(model_path / 'classifier.joblib')
                self.categories = joblib.load(model_path / 'categories.joblib')
            except (FileNotFoundError, Exception):
                self._create_default_model()
        else:
            self._create_default_model()
    
    def _create_default_model(self):
        """Create a default model with basic categories."""
        if SKLEARN_AVAILABLE:
            self.model = Pipeline([
                ('tfidf', TfidfVectorizer(max_features=5000, ngram_range=(1, 2))),
                ('clf', MultinomialNB())
            ])
        self.categories = list(Category.objects.values_list('name', flat=True))
    
    def train(self, force_retrain=False):
        """Train the classifier using training data."""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn is required for training")
        
        training_data = TrainingData.objects.filter(is_validated=True)
        
        if training_data.count() < 10:
            raise ValueError("Insufficient training data (minimum 10 samples required)")
        
        texts = [self.preprocessor.preprocess(td.text) for td in training_data]
        labels = [td.category.name for td in training_data]
        
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42
        )
        
        self.model.fit(X_train, y_train)
        accuracy = self.model.score(X_test, y_test)
        
        # Save model
        model_path = getattr(settings, 'NLP_MODEL_PATH', None)
        if model_path:
            model_path.mkdir(parents=True, exist_ok=True)
            joblib.dump(self.model, model_path / 'classifier.joblib')
            joblib.dump(self.categories, model_path / 'categories.joblib')
        
        return {'accuracy': accuracy, 'samples': len(texts)}
    
    def classify(self, opportunity):
        """Classify an opportunity."""
        start_time = time.time()
        
        # Combine title and description for classification
        text = f"{opportunity.title} {opportunity.description}"
        processed_text = self.preprocessor.preprocess(text)
        
        # Extract keywords
        keywords = self.preprocessor.extract_keywords(text)
        
        # Get classification
        if self.model and SKLEARN_AVAILABLE and hasattr(self.model, 'predict'):
            try:
                prediction = self.model.predict([processed_text])[0]
                probabilities = self.model.predict_proba([processed_text])[0]
                confidence = max(probabilities)
                
                category_scores = dict(zip(
                    self.model.classes_,
                    [float(p) for p in probabilities]
                ))
            except Exception:
                prediction, confidence, category_scores = self._keyword_classify(text)
        else:
            prediction, confidence, category_scores = self._keyword_classify(text)
        
        processing_time = time.time() - start_time
        
        # Get or create category
        primary_category, _ = Category.objects.get_or_create(
            name=prediction,
            defaults={'slug': prediction.lower().replace(' ', '-')}
        )
        
        # Create or update classification result
        result, created = ClassificationResult.objects.update_or_create(
            opportunity=opportunity,
            defaults={
                'primary_category': primary_category,
                'confidence_score': confidence,
                'category_scores': category_scores,
                'extracted_keywords': keywords,
                'model_version': self.MODEL_VERSION,
                'processing_time': processing_time,
            }
        )
        
        return result
    
    def _keyword_classify(self, text):
        """Fallback keyword-based classification."""
        text_lower = text.lower()
        
        keyword_categories = {
            'Scholarship': ['scholarship', 'financial aid', 'tuition', 'award', 'merit'],
            'Fellowship': ['fellowship', 'fellow', 'postdoc', 'doctoral'],
            'Internship': ['internship', 'intern', 'summer program', 'work experience'],
            'Research': ['research', 'lab', 'study', 'investigation', 'experiment'],
            'Grant': ['grant', 'funding', 'proposal', 'project funding'],
            'Conference': ['conference', 'symposium', 'summit', 'convention'],
            'Workshop': ['workshop', 'training', 'seminar', 'bootcamp'],
            'Competition': ['competition', 'contest', 'challenge', 'hackathon'],
        }
        
        scores = {}
        for category, keywords in keyword_categories.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            scores[category] = score / len(keywords) if keywords else 0
        
        if scores:
            best_category = max(scores, key=scores.get)
            confidence = scores[best_category]
        else:
            best_category = 'Other'
            confidence = 0.0
        
        return best_category, confidence, scores


def classify_all_opportunities():
    """Classify all unclassified opportunities."""
    from opportunity_extraction.models import Opportunity
    
    classifier = OpportunityClassifier()
    unclassified = Opportunity.objects.filter(
        classification__isnull=True,
        is_active=True
    )
    
    results = []
    for opp in unclassified:
        result = classifier.classify(opp)
        results.append(result)
    
    return {'classified': len(results)}
