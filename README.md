# 🎓 IvyLeague OpportunityNetwork

## Real-Time Ivy League Opportunity Intelligence & Student Competency Network

A comprehensive Django-based platform that aggregates, classifies, and personalizes opportunities from Ivy League universities while building a student competency network with social features and gamification.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Django](https://img.shields.io/badge/Django-4.2+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Project Structure](#project-structure)
- [Modules](#modules)
- [API Endpoints](#api-endpoints)
- [Testing](#testing)
- [Configuration](#configuration)
- [Contributing](#contributing)
- [License](#license)

---

## 🌟 Overview

IvyLeague OpportunityNetwork is a full-stack Django application designed to help students discover and apply to opportunities at Ivy League universities. The platform combines:

- **Real-time web scraping** to monitor university websites for new opportunities
- **AI-powered classification** using NLP to categorize and match opportunities
- **Personalized recommendations** based on student profiles and interests
- **Auto-application system** with form detection and auto-fill capabilities
- **Academic community platform** with social features
- **Gamified ranking system** (InCoScore) to track student competencies

### Supported Universities

- Harvard University
- Yale University
- Princeton University
- Columbia University
- University of Pennsylvania
- Brown University
- Dartmouth College
- Cornell University

---

## ✨ Features

### 1. Real-Time Opportunity Extraction
- Automated web scraping of Ivy League university websites
- Change detection to identify new and updated opportunities
- Configurable scraping selectors per university
- Scraping logs and status monitoring

### 2. AI-Based Domain Classification
- NLP text preprocessing and analysis
- Machine learning classifiers (Naive Bayes, TF-IDF)
- Keyword extraction and entity recognition
- Category and domain area assignment
- Confidence scoring

### 3. Student Profile & Personalization
- Comprehensive student profiles (education, skills, experience)
- Interest-based opportunity matching
- Personalized recommendation feed
- Saved/bookmarked opportunities
- Profile completion tracking

### 4. Auto-Application System
- Form detection on application pages
- Automatic field mapping to profile data
- Auto-fill script generation
- Application tracking and status management
- Document management (resumes, transcripts, etc.)

### 5. Academic Community Platform
- Posts, comments, and likes
- Community groups by interest/field
- Real-time chat messaging
- User following system
- Notifications

### 6. InCoScore Ranking Engine
- Multi-dimensional competency scoring:
  - Academic (30%)
  - Research (25%)
  - Extracurricular (20%)
  - Leadership (15%)
  - Community Engagement (10%)
- Global and category leaderboards
- Achievement badges (Bronze, Silver, Gold, Platinum)
- Score history tracking

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Templates)                      │
│              Bootstrap 5 + Custom CSS + JavaScript           │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                     Django Views Layer                       │
│         Class-Based Views + Function-Based API Views         │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    Business Logic Layer                      │
│  Scraper │ Classifier │ Recommender │ FormDetector │ Scorer │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                      Django ORM Layer                        │
│                    Models & Querysets                        │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                        Database                              │
│                  SQLite / PostgreSQL                         │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Step 1: Clone the Repository

```bash
cd /Users/aryamannain
git clone <repository-url> IvyLeagueOpportunityNetwork
cd IvyLeagueOpportunityNetwork
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Download NLP Models (Optional)

```bash
python -m nltk.downloader stopwords punkt wordnet
python -m spacy download en_core_web_sm
```

### Step 5: Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 6: Create Superuser

```bash
python manage.py createsuperuser
```

### Step 7: Run Development Server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000` in your browser.

---

## 📁 Project Structure

```
IvyLeagueOpportunityNetwork/
├── IvyLeagueOpportunityNetwork/    # Main project configuration
│   ├── __init__.py
│   ├── settings.py                 # Django settings
│   ├── urls.py                     # Root URL configuration
│   ├── wsgi.py                     # WSGI configuration
│   └── asgi.py                     # ASGI configuration
│
├── opportunity_extraction/          # Opportunity scraping module
│   ├── models.py                   # University, Opportunity, ScrapingLog
│   ├── views.py                    # List, Detail, API views
│   ├── scraper.py                  # Web scraping logic
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── classification/                  # AI classification module
│   ├── models.py                   # Category, DomainArea, ClassificationResult
│   ├── views.py                    # Classification views
│   ├── classifier.py               # NLP classifier logic
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── student_profile/                 # Student profile module
│   ├── models.py                   # StudentProfile, Skill, Education, etc.
│   ├── views.py                    # Profile views
│   ├── recommendations.py          # Recommendation engine
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── auto_application/                # Auto-application module
│   ├── models.py                   # FormTemplate, Application, etc.
│   ├── views.py                    # Application views
│   ├── form_detector.py            # Form detection & auto-fill
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── community/                       # Community platform module
│   ├── models.py                   # Group, Post, Comment, Chat, etc.
│   ├── views.py                    # Community views
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── ranking_engine/                  # InCoScore ranking module
│   ├── models.py                   # InCoScore, Badge, Leaderboard
│   ├── views.py                    # Ranking views
│   ├── scoring.py                  # Score calculation logic
│   ├── admin.py                    # Admin configuration
│   ├── urls.py                     # URL patterns
│   └── tests.py                    # Unit tests
│
├── templates/                       # HTML templates
│   ├── base.html                   # Base template
│   ├── home.html                   # Homepage
│   └── [app_name]/                 # App-specific templates
│
├── static/                          # Static files
│   ├── css/
│   │   └── style.css               # Custom styles
│   └── js/
│       └── main.js                 # Custom JavaScript
│
├── media/                           # User-uploaded files
├── manage.py                        # Django management script
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

---

## 📦 Modules

### Opportunity Extraction Module

**Models:**
- `University` - Ivy League university information and scraping config
- `Opportunity` - Extracted opportunities with metadata
- `ScrapingLog` - Scraping activity logs

**Key Features:**
- Configurable CSS selectors per university
- Content hashing for change detection
- Automatic deadline tracking

### Classification Module

**Models:**
- `Category` - Hierarchical opportunity categories
- `DomainArea` - Academic/professional domains
- `ClassificationResult` - ML classification results
- `TrainingData` - Training data for classifiers

**Key Features:**
- TF-IDF vectorization
- Naive Bayes classification
- Keyword-based fallback classification

### Student Profile Module

**Models:**
- `StudentProfile` - Extended user profile
- `Skill` / `StudentSkill` - Skills with proficiency
- `Education` - Educational history
- `Experience` - Work/research experience
- `Achievement` - Awards and achievements
- `SavedOpportunity` - Bookmarked opportunities

**Key Features:**
- Profile completion tracking
- Interest-based matching
- Personalized feed generation

### Auto-Application Module

**Models:**
- `FormTemplate` - Detected form structures
- `FormField` - Individual form fields with mappings
- `Application` - Application submissions
- `ApplicationDocument` - Uploaded documents
- `ApplicationLog` - Activity logs

**Key Features:**
- Automatic form field detection
- Profile-to-form field mapping
- JavaScript auto-fill script generation

### Community Module

**Models:**
- `Group` - Community groups
- `Post` - User posts
- `Comment` - Post comments (nested)
- `Like` - Post/comment likes
- `ChatRoom` / `Message` - Chat system
- `Notification` - User notifications
- `Follow` - User following

**Key Features:**
- Multiple post types (text, link, image, poll)
- Nested comments
- Real-time notifications

### Ranking Engine Module

**Models:**
- `InCoScore` - Student competency scores
- `ScoreHistory` - Historical score tracking
- `Badge` / `EarnedBadge` - Achievement badges
- `LeaderboardEntry` - Cached leaderboard data
- `ScoreParameter` - Configurable scoring parameters

**Key Features:**
- Multi-dimensional scoring algorithm
- Automatic badge awarding
- Global and filtered leaderboards

---

## 🔌 API Endpoints

### Opportunities
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/opportunities/` | List all opportunities |
| GET | `/opportunities/<id>/` | Opportunity details |
| POST | `/opportunities/api/scrape/<university_id>/` | Trigger scraping |
| GET | `/opportunities/api/status/` | Scraping status |

### Classification
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/classification/categories/` | List categories |
| POST | `/classification/api/classify/<opportunity_id>/` | Classify opportunity |
| GET | `/classification/api/stats/` | Classification stats |

### Student Profile
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/profile/` | View profile |
| GET | `/profile/feed/` | Personalized feed |
| POST | `/profile/api/save/<opportunity_id>/` | Save opportunity |
| GET | `/profile/api/feed/` | Feed API |

### Applications
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/applications/` | List applications |
| POST | `/applications/create/<opportunity_id>/` | Create application |
| POST | `/applications/api/detect-form/` | Detect form |
| GET | `/applications/api/autofill/<application_id>/` | Get autofill data |

### Community
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/community/posts/` | List posts |
| POST | `/community/api/posts/<post_id>/like/` | Like post |
| POST | `/community/api/posts/<post_id>/comment/` | Add comment |
| POST | `/community/api/groups/<group_id>/join/` | Join group |

### Ranking
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/ranking/leaderboard/` | View leaderboard |
| GET | `/ranking/my-score/` | View my score |
| POST | `/ranking/api/calculate/` | Calculate score |
| GET | `/ranking/api/leaderboard/` | Leaderboard API |

---

## 🧪 Testing

Run all tests:
```bash
python manage.py test
```

Run tests for a specific app:
```bash
python manage.py test opportunity_extraction
python manage.py test classification
python manage.py test student_profile
python manage.py test auto_application
python manage.py test community
python manage.py test ranking_engine
```

Run with coverage:
```bash
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///db.sqlite3
ALLOWED_HOSTS=localhost,127.0.0.1
```

### InCoScore Weights

Configure in `settings.py`:

```python
INCOSCORE_WEIGHTS = {
    'academic': 0.30,
    'research': 0.25,
    'extracurricular': 0.20,
    'leadership': 0.15,
    'community_engagement': 0.10,
}
```

### Scraping Interval

```python
OPPORTUNITY_SCRAPING_INTERVAL = 3600  # seconds
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 👨‍💻 Author

**Aryaman Nain**

- GitHub: [@aryamannain](https://github.com/aryamannain)

---

## 🙏 Acknowledgments

- Django Framework
- Bootstrap 5
- Font Awesome
- NLTK & scikit-learn
- BeautifulSoup4

---

*Built with ❤️ for ambitious students pursuing Ivy League opportunities*
