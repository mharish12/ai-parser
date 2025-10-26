# Document Parser - AI-Powered Document Processing & Q&A System

A comprehensive document processing and Q&A system built with FastAPI, React, and AI technologies. Upload documents, extract text, generate embeddings, and ask questions about your content with built-in guardrails and security features.

## 🚀 Features

### Document Processing

- **Multi-format Support**: PDF, Word (DOCX/DOC), Text, Images (PNG/JPG/JPEG)
- **OCR Capabilities**: Automatic text extraction from scanned documents using Tesseract
- **Intelligent Chunking**: Smart text segmentation with overlap for better context
- **Metadata Extraction**: Title, author, page count, and other document properties

### AI-Powered Q&A

- **Vector Search**: Semantic similarity search using embeddings
- **Contextual Answers**: AI-generated responses based on document content
- **Multi-document Support**: Query across all documents or specific ones
- **Confidence Scoring**: Reliability indicators for generated answers

### Security & Guardrails

- **PII Detection**: Automatic detection and redaction of sensitive information
- **Content Filtering**: Block malicious or inappropriate content
- **Rate Limiting**: Prevent abuse with configurable request limits
- **Authentication**: JWT-based user authentication and authorization

### User Interface

- **Modern React UI**: Clean, responsive interface with Tailwind CSS
- **Document Management**: Upload, view, and manage documents
- **Chat Interface**: Interactive Q&A with document context
- **Real-time Status**: Live processing status and progress indicators

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Frontend│    │  FastAPI Backend│    │  PostgreSQL +   │
│                 │◄──►│                 │◄──►│  pgvector       │
│  - Upload UI    │    │  - Document API │    │                 │
│  - Chat Interface│   │  - Query Engine │    │  - Vector Store │
│  - Dashboard    │    │  - Guardrails   │    │  - Metadata     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │  AI Services    │
                       │                 │
                       │  - OpenAI API   │
                       │  - Embeddings   │
                       │  - OCR (Tesseract)│
                       └─────────────────┘
```

## 🛠️ Technology Stack

### Backend

- **FastAPI**: Modern, fast web framework for building APIs
- **PostgreSQL + pgvector**: Vector database for embeddings storage
- **SQLAlchemy**: ORM for database operations
- **PyMuPDF/pdfplumber**: PDF text extraction
- **Tesseract**: OCR for image processing
- **OpenAI API**: Embeddings and text generation
- **JWT**: Authentication and authorization

### Frontend

- **React 18**: Modern UI library
- **Tailwind CSS**: Utility-first CSS framework
- **Axios**: HTTP client for API communication
- **React Router**: Client-side routing
- **Lucide React**: Beautiful icons

### AI/ML

- **OpenAI GPT-4**: Text generation and embeddings
- **Sentence Transformers**: Alternative embedding models
- **Tesseract OCR**: Optical character recognition
- **Vector Similarity Search**: Semantic document retrieval

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### Using Docker Compose (Recommended)

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd document-parser
   ```

2. **Set up environment variables**

   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

3. **Start the services**

   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Local Development

1. **Backend Setup**

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

2. **Frontend Setup**

   ```bash
   npm install
   npm start
   ```

3. **Database Setup**
   ```bash
   # Install PostgreSQL with pgvector extension
   # Create database and run migrations
   ```

## 📋 Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/document_parser
POSTGRES_DB=document_parser
POSTGRES_USER=user
POSTGRES_PASSWORD=password

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# Security
SECRET_KEY=your_secret_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60

# File Upload
MAX_FILE_SIZE_MB=50
ALLOWED_FILE_TYPES=pdf,docx,doc,txt,png,jpg,jpeg

# Vector Database
VECTOR_DIMENSION=1536
SIMILARITY_THRESHOLD=0.7
```

## 🔧 API Endpoints

### Authentication

- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/me` - Get current user info

### Documents

- `POST /api/documents/upload` - Upload document
- `GET /api/documents/` - List user documents
- `GET /api/documents/{id}` - Get document details
- `DELETE /api/documents/{id}` - Delete document
- `GET /api/documents/{id}/summary` - Get document summary

### Query

- `POST /api/query/ask` - Ask question about documents
- `POST /api/query/summarize` - Summarize document
- `GET /api/query/history` - Get query history

## 🛡️ Security Features

### Guardrails

- **PII Detection**: Automatically detects and redacts:
  - Email addresses
  - Phone numbers
  - Social Security Numbers
  - Credit card numbers
  - Physical addresses
  - Names

### Content Validation

- **Malicious Content**: Blocks script injection and harmful patterns
- **Confidence Scoring**: Only returns answers above threshold
- **Response Validation**: Ensures answers cite document context
- **Rate Limiting**: Prevents abuse with per-user limits

### Authentication

- **JWT Tokens**: Secure authentication with configurable expiration
- **Password Hashing**: Bcrypt for secure password storage
- **User Roles**: Basic RBAC for admin vs regular users

## 📊 Performance

### Optimizations

- **Vector Indexing**: Efficient similarity search with pgvector
- **Chunking Strategy**: Optimal text segmentation for context
- **Caching**: Redis for session and query caching
- **Background Processing**: Async document processing
- **Connection Pooling**: Efficient database connections

### Scalability

- **Horizontal Scaling**: Stateless backend design
- **Database Sharding**: Ready for multi-tenant architecture
- **CDN Ready**: Static assets optimized for CDN delivery
- **Load Balancing**: Compatible with reverse proxies

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
npm test

# Integration tests
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

## 📈 Monitoring

### Health Checks

- Application health: `GET /health`
- Database connectivity
- External service availability

### Logging

- Structured logging with correlation IDs
- Request/response logging
- Error tracking and alerting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

- Create an issue in the repository
- Check the documentation
- Review the API docs at `/docs`

## 🔮 Roadmap

- [ ] Advanced document types (Excel, PowerPoint)
- [ ] Multi-language support
- [ ] Advanced analytics and insights
- [ ] API rate limiting per user tier
- [ ] Document versioning
- [ ] Collaborative features
- [ ] Mobile app
- [ ] Enterprise SSO integration
