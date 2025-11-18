# AI Pre-visualization Platform

Transform scripts, storyboards, and shot descriptions into rough-cut video content. This platform enables filmmakers, advertisers, and content creators to visualize their concepts before committing to full production.

## Features

### Core Engines
- **Script Parsing Engine** - Parse Fountain, Final Draft (.fdx), and PDF screenplay formats
- **Storyboard Interpretation** - Analyze storyboard frames to extract composition, camera angles, and shot planning
- **Cinematic Language Processor** - Understand film terminology (pan, tilt, dolly, etc.) and translate to generation parameters
- **Shot Planning Engine** - Auto-generate shot sequences from scripts with proper coverage
- **Character Consistency Manager** - Maintain consistent character appearance across shots
- **Continuity Validator** - Check for continuity errors in costume, props, lighting, and positions
- **Audio Direction Controller** - Generate placeholder dialogue, music, and sound effects
- **Edit Assembly System** - Assemble shots into editable timelines with transitions

### Platform Features
- Project management with scenes and shots
- Visual treatment selection (genre, color palette, lighting)
- Shot-by-shot refinement with real-time preview
- Character profile management with reference images
- Team collaboration with role-based access
- Export to professional formats (Premiere XML, Final Cut XML, DaVinci EDL)

## Tech Stack

### Backend
- **FastAPI** - Modern async Python web framework
- **PostgreSQL** - Database with SQLAlchemy ORM
- **Redis** - Caching and task queue
- **Celery** - Background job processing

### Frontend
- **React 18** with TypeScript
- **TailwindCSS** - Utility-first styling
- **React Query** - Server state management
- **Zustand** - Client state management
- **React Router** - Navigation

## Getting Started

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### Quick Start with Docker

```bash
# Clone the repository
git clone https://github.com/your-org/previz-platform.git
cd previz-platform

# Start all services
docker-compose up -d

# The application will be available at:
# - Frontend: http://localhost:3000
# - Backend API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
```

### Local Development

#### Backend
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   ├── core/          # Configuration, database, security
│   │   ├── engines/       # Core processing engines
│   │   ├── models/        # Database models
│   │   └── services/      # Business logic
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # Reusable components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API services
│   │   ├── store/         # State management
│   │   └── types/         # TypeScript types
│   └── package.json
└── docker-compose.yml
```

## API Documentation

Once running, access the interactive API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Usage

### 1. Create a Project
Start by creating a new project and specifying the visual treatment (genre, aspect ratio, etc.).

### 2. Import Content
- **Script**: Upload .fountain, .fdx, or .pdf screenplay files
- **Storyboard**: Upload image frames for visual reference

### 3. Plan Shots
Use auto-planning to generate shot sequences or create shots manually. Each shot includes:
- Shot type (wide, medium, close-up, etc.)
- Camera movement (static, pan, dolly, etc.)
- Duration and timing

### 4. Generate Pre-viz
Generate video for individual shots or batch generate entire scenes. The system creates:
- Video with specified camera work
- Placeholder audio (dialogue, music, SFX)

### 5. Assemble and Export
- Arrange shots on the timeline
- Add transitions
- Export to professional editing software

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `REDIS_URL` | Redis connection string | Required |
| `SECRET_KEY` | JWT signing key | Required |
| `VEO_API_KEY` | VEO API key for video generation | Optional |
| `OPENAI_API_KEY` | OpenAI API key | Optional |

### Subscription Tiers

| Tier | Shots/Month | Features |
|------|-------------|----------|
| Free | 10 | Basic features |
| Individual | 100 | Full features |
| Professional | 500 | Team collaboration |
| Enterprise | Unlimited | Custom integration |

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Roadmap

### Phase 1 (Months 1-3)
- [x] Core script parsing
- [x] Shot planning engine
- [x] Basic generation workflow

### Phase 2 (Months 4-6)
- [x] Multi-scene sequences
- [x] Storyboard input
- [x] Character consistency
- [x] Collaboration features

### Phase 3 (Months 7-9)
- [ ] Advanced audio generation
- [ ] Project management for large productions
- [ ] Professional export formats

### Phase 4 (Months 10-12)
- [ ] Style matching from reference videos
- [ ] Enterprise features
- [ ] API access for integration

## Support

For support, please open an issue on GitHub or contact support@previz-platform.com.
