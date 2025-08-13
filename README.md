# Intelligent PDF Reading & Insights Platform

## Adobe Hackathon 2025 - From Brains to Experience

A next-generation interactive PDF reader that combines AI-powered insights, real-time collaboration, voice interaction, visualizations, and document memory to deliver an unmatched reading experience.

## 🚀 Features

### Core Features (CPU-optimized, <10s response time)
- **100% Fidelity PDF Rendering** using Adobe PDF Embed API
- **Context-Aware Navigation** with related sections from same/other PDFs
- **Smart Recommendations** with 1-2 sentence snippet explanations
- **Document History** maintaining previous chats and PDF context
- **Offline Mode** for base features without internet

### AI-Powered Features (LLM-enhanced)
- **Insights Bulb** - Key insights, "Did you know?" facts, contradictions
- **Podcast Mode** - Narrated overviews with Azure TTS
- **Voice Assistant** - Voice commands and Q&A interaction
- **Mind Map Visualization** - Interactive concept graphs
- **Cross-Document Intelligence** - Connections across multiple PDFs

### Advanced Features
- Version comparison ("What Changed?" view)
- Reading heatmap analytics
- Auto-slide export (summaries to PPTX)
- Task extraction with calendar sync

## 🏗️ Architecture

```
├── frontend/          # React + Tailwind + ShadCN/UI
├── backend/           # FastAPI + Python
├── ai-services/       # LLM integration & embeddings
├── docker/           # Docker configurations
└── docs/             # Documentation & setup guides
```

### Tech Stack
- **Frontend**: React 18, Tailwind CSS, ShadCN/UI, Adobe PDF Embed API
- **Backend**: FastAPI, PyMuPDF, sentence-transformers, FAISS
- **Database**: PostgreSQL (metadata), Redis (caching)
- **AI**: Gemini-2.5-Flash, sentence-transformers (MiniLM)
- **TTS**: Azure Text-to-Speech
- **Deployment**: Docker, Docker Compose

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for development)
- Python 3.9+ (for development)

### Environment Setup
```bash
# Clone the repository
git clone <repository-url>
cd adobe-pdf-insights

# Copy environment template
cp .env.example .env

# Edit .env with your API keys:
# - GEMINI_API_KEY
# - AZURE_TTS_KEY
# - AZURE_TTS_ENDPOINT
```

### Development Mode
```bash
# Start all services
docker-compose up -d

# Frontend will be available at http://localhost:3000
# Backend API at http://localhost:8000
```

### Production Build
```bash
# Build the application
docker build --platform linux/amd64 -t your-image-identifier .

# Run with environment variables
docker run -e LLM_PROVIDER=gemini \
  -e GOOGLE_APPLICATION_CREDENTIALS=<PATH_TO_CREDS> \
  -e GEMINI_MODEL=gemini-2.5-flash \
  -e TTS_PROVIDER=azure \
  -e AZURE_TTS_KEY=<TTS_KEY> \
  -e AZURE_TTS_ENDPOINT=<TTS_ENDPOINT> \
  -p 8080:8080 your-image-identifier
```

## 📋 API Documentation

### Core Endpoints
- `POST /api/upload` - Upload PDF documents
- `GET /api/documents` - List uploaded documents
- `POST /api/related-sections` - Get related sections (CPU-optimized)
- `POST /api/insights` - Generate AI insights
- `POST /api/podcast` - Generate narrated overview
- `POST /api/voice-query` - Process voice commands

### Performance Requirements
- Related sections API: <10 seconds response time
- Accuracy: ≥80% for relevant section highlights
- Browser compatibility: Chrome (primary target)

## 🧪 Testing

```bash
# Run backend tests
cd backend && python -m pytest

# Run frontend tests
cd frontend && npm test

# Performance testing
python scripts/test_performance.py
```

## 📊 Evaluation Metrics
- Time saved in document comprehension
- Accuracy of related section recommendations
- User engagement with AI features
- Response time performance

## 🎯 Hackathon Deliverables
- ✅ Working prototype with demo environment
- ✅ Private GitHub repository
- ✅ Comprehensive README with setup instructions
- ✅ Pitch deck (5-6 slides)
- ✅ Optional demo video (<2 min)

## 🏆 Key Innovation Points
1. **CPU-First Architecture** - Base features work offline without LLM calls
2. **Multi-Modal Interaction** - Voice, visual, and text-based interfaces
3. **Cross-Document Intelligence** - Connections across document library
4. **Real-Time Insights** - Context-aware recommendations and explanations
5. **Accessibility Focus** - Voice navigation and audio narration

## 📝 License
This project is developed for the Adobe Hackathon 2025.

---
**Theme**: From Brains to Experience – Make It Real  
**Challenge**: Connecting the Dots Challenge  
**Team**: [Your Team Name]
