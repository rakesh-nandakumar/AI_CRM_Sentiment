# Social Listening CRM MVP

A production-ready social listening CRM system that monitors brand mentions across Twitter/X in real-time, analyzes sentiment, manages CRM contacts, and provides actionable insights.

## Features

### Core Functionality
- **Real-time Social Media Monitoring**: Uses Twitter v2 Filtered Stream API to track hashtags
- **Multi-language Support**: Detects 100+ languages, translates Sinhala/Tamil to English via Gemini AI
- **Advanced Sentiment Analysis**: Fine-tuned RoBERTa model for binary sentiment classification (POS/NEG)
- **CRM Integration**: Automatic contact creation and management with running counters
- **Smart Alerts**: RED alerts when negative sentiment ≥40% or momentum spikes ≥20pp in 15 minutes
- **Real-time Dashboard**: Live updates via Socket.IO with KPIs, charts, and latest posts

### Technical Stack

**Backend (Python 3.11)**
- Flask with blueprints architecture
- JWT authentication
- Flask-SocketIO for real-time communication
- SQLAlchemy + Alembic for database management
- Tweepy v2 for Twitter streaming
- Google Gemini AI for translation
- Transformers + PyTorch for sentiment analysis

**Frontend (Next.js 14)**
- App Router with TypeScript
- Tailwind CSS + shadcn/ui components
- Recharts for data visualization
- Socket.IO client for real-time updates
- Responsive design with mobile support

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (optional)
- Twitter API v2 Bearer Token
- Google Gemini API Key

### Environment Setup

1. **Backend Environment**
```bash
cd backend
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
```env
# Twitter API (provided in .env)
TWITTER_BEARER_TOKEN=your_twitter_bearer_token

# Gemini AI
GEMINI_API_KEY=your_gemini_api_key

# Model directory
MODEL_DIR=/path/to/your/roberta/model

# Security
SECRET_KEY=your_secret_key
JWT_SECRET=your_jwt_secret
```

### Running with Docker (Recommended)

```bash
# Build and start all services
docker-compose up --build

# The application will be available at:
# Frontend: http://localhost:3000
# Backend API: http://localhost:5000
```

### Manual Setup

**Backend**
```bash
cd backend
pip install -r requirements.txt
python app.py
```

**Frontend**
```bash
npm install
npm run dev
```

## API Documentation

### Authentication Endpoints
- `POST /auth/register` - Register new user with product name and hashtags
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user profile

### Profile Management
- `PUT /me` - Update user profile

### Hashtag Management
- `GET /hashtags` - List user's hashtags
- `POST /hashtags` - Add new hashtag
- `DELETE /hashtags/{id}` - Remove hashtag

### Stream Control
- `POST /stream/start` - Start real-time monitoring
- `POST /stream/stop` - Stop monitoring
- `GET /stream/status` - Check stream status

### Posts & Analytics
- `GET /posts/latest` - Get latest posts (paginated)
- `GET /stats/summary` - Get summary statistics
- `GET /stats/timeseries` - Get 24-hour time series data
- `GET /stats/contacts/top` - Get top promoters/detractors

### Debug (Development)
- `GET /debug/selftest` - System health check (when ENABLE_DEBUG_ENDPOINTS=true)

## Database Schema

### Users
- id, email, password_hash, product_name, created_at, updated_at

### Hashtags
- id, user_id, tag, created_at

### Posts
- id, user_id, tweet_id, author_id, author_handle, text, lang, translated_text
- sentiment_label, sentiment_prob, created_at, tweet_created_at

### CRM Contacts
- id, user_id, platform_user_id, handle, display_name, lang
- first_seen, last_seen, total_posts, pos_posts, neg_posts
- last_sentiment, last_prob

## Key Components

### Language Detection & Translation
- Uses `langdetect` for language identification
- Prioritizes Sinhala (si) and Tamil (ta) detection
- Gemini AI with strict JSON prompts for translation
- Preserves hashtags, @mentions, URLs, and brand names

### Sentiment Analysis
- Fine-tuned RoBERTa model loaded from MODEL_DIR
- Binary classification: POS/NEG with confidence scores
- Fallback to keyword-based analysis if model unavailable

### CRM Contact Management
- Auto-creates contacts for new tweet authors
- Updates running counters: total_posts, pos_posts, neg_posts
- Tracks last_sentiment, last_prob, first_seen, last_seen

### Alert System
- Monitors last 100 posts for negative sentiment ≥40%
- Detects momentum changes ≥20pp in last 15 minutes
- Real-time alerts via Socket.IO

### Real-time Architecture
- Tweepy StreamingClient with author hydration
- Background processing threads
- Socket.IO rooms per user
- Queue-based message processing

## Development

### Running Tests
```bash
cd backend
python -m pytest tests/
```

### Database Migrations
```bash
cd backend
alembic upgrade head
```

### Debug Mode
Set `ENABLE_DEBUG_ENDPOINTS=true` in `.env` to enable the `/debug/selftest` endpoint for system diagnostics.

## Production Deployment

### Security Checklist
- [ ] Change default SECRET_KEY and JWT_SECRET
- [ ] Set ENABLE_DEBUG_ENDPOINTS=false
- [ ] Use HTTPS in production
- [ ] Implement rate limiting
- [ ] Set up monitoring and logging

### Scaling Considerations
- Use Redis for Socket.IO scaling across multiple instances
- Implement message queues (RabbitMQ/Redis) for stream processing
- Use PostgreSQL instead of SQLite for production
- Set up load balancing for the Flask backend

## License

MIT License - see LICENSE file for details.