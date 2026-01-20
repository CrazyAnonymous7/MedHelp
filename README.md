# MedHelp AI - Advanced Medical Imaging Analysis

MedHelp AI is a professional, hospital-grade platform designed for the intelligent analysis of lung X-ray reports. Using state-of-the-art AI models, MedHelp transforms complex medical imaging data into clear, actionable insights for both patients and healthcare providers.

## 🚀 Key Features

- **Multi-Format Analysis**: Supports both image (JPEG, PNG) and PDF report analysis using Gemini Vision and RAG technology.
- **Professional PDF Reports**: Generates high-fidelity, hospital-branded PDF reports containing analysis summaries, key findings, areas of concern, and professional medical disclaimers.
- **Interactive AI Chat**: A real-time, context-aware Q&A system that allows users to ask specific questions about their X-ray results.
- **Patient Dashboard**: Comprehensive history of all uploaded reports with status tracking and easy access to historical analysis.
- **Full Responsiveness**: Optimized for high-performance use on desktops, tablets, and mobile devices.
- **Data Security**: Secure authentication and private data management for sensitive medical information.

## 🛠 Tech Stack

### Backend
- **Framework**: Django & Django REST Framework
- **Task Queue**: Celery & Redis
- **AI/ML**: Google Gemini API (Vision & Pro)
- **PDF Generation**: ReportLab
- **Database**: PostgreSQL / SQLite

### Frontend
- **Framework**: React with TypeScript
- **Styling**: Tailwind CSS 4
- **Icons**: Lucide React
- **Build Tool**: Vite
- **API Client**: Axios

## 📦 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Redis Server (for Celery)

### Backend Setup
1. Navigate to `backend/`
2. Create virtual environment: `python -m venv .venv`
3. Activate: `source .venv/bin/activate` or `.venv\Scripts\activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Configure `.env` with your Gemini API Key and database settings.
6. Run migrations: `python manage.py migrate`
7. Start server: `python manage.py runserver`

### Frontend Setup
1. Navigate to `frontend/`
2. Install dependencies: `npm install`
3. Start dev server: `npm run dev`

## ⚖️ Disclaimer

MedHelp is a demonstration tool providing AI-generated insights. It is **not** a diagnostic tool and does not provide medical advice. Always consult with a qualified healthcare professional regarding any medical condition or imaging result.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
