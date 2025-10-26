# Product Extraction and Training System

This document describes the new product extraction and training features added to the Document Parser application.

## Features

### 1. Multi-File Product Extraction

- Upload multiple files (PDF, DOCX, TXT, PNG, JPG, JPEG) simultaneously
- Process chat messages containing product information
- Extract product names, SKUs, prices, quantities, and descriptions using OCR and NLP
- Real-time processing status with progress tracking

### 2. OCR and NLP Processing

- **EasyOCR** for image text extraction
- **spaCy** for natural language processing
- **Pattern matching** for SKU, price, and quantity detection
- **Confidence scoring** for extraction accuracy

### 3. Training Interface

- Review and correct extracted product data
- Submit training data to improve model accuracy
- Verify or reject training examples
- Track training data status and statistics

## API Endpoints

### Product Extraction

- `POST /api/products/extract` - Extract products from files and chat messages
- `GET /api/products/sessions` - List extraction sessions
- `GET /api/products/sessions/{session_id}/products` - Get products from a session

### Product Management

- `GET /api/products` - List all products with search
- `DELETE /api/products/{product_id}` - Delete a product

### Training Data

- `POST /api/products/train` - Submit training data corrections
- `GET /api/products/training-data` - Get training data for review

## Database Schema

### Products Table

```sql
CREATE TABLE products (
    id UUID PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    sku VARCHAR(100) UNIQUE,
    description TEXT,
    price FLOAT,
    category VARCHAR(200),
    brand VARCHAR(200),
    quantity INTEGER,
    unit VARCHAR(50),
    confidence_score FLOAT DEFAULT 0.0,
    extraction_method VARCHAR(50) DEFAULT 'ocr',
    source_document_id UUID REFERENCES documents(id),
    raw_text TEXT,
    bounding_box JSON,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Product Training Data Table

```sql
CREATE TABLE product_training_data (
    id UUID PRIMARY KEY,
    product_id UUID REFERENCES products(id),
    raw_text TEXT NOT NULL,
    image_path VARCHAR(500),
    corrected_name VARCHAR(500),
    corrected_sku VARCHAR(100),
    corrected_description TEXT,
    corrected_price FLOAT,
    corrected_category VARCHAR(200),
    corrected_brand VARCHAR(200),
    corrected_quantity INTEGER,
    corrected_unit VARCHAR(50),
    is_verified INTEGER DEFAULT 0, -- 0: pending, 1: verified, -1: rejected
    verified_by VARCHAR(100),
    verification_notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Extraction Sessions Table

```sql
CREATE TABLE extraction_sessions (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    session_name VARCHAR(200) NOT NULL,
    uploaded_files JSON,
    chat_messages JSON,
    extracted_products JSON,
    extraction_status VARCHAR(50) DEFAULT 'pending',
    error_message TEXT,
    total_files INTEGER DEFAULT 0,
    processed_files INTEGER DEFAULT 0,
    total_products_found INTEGER DEFAULT 0,
    confidence_avg FLOAT DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);
```

## Installation and Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install spaCy Model

```bash
python install_spacy_model.py
# Or manually:
python -m spacy download en_core_web_sm
```

### 3. Run Database Migration

```bash
cd backend
python migrations/add_product_tables.py
```

### 4. Start the Application

```bash
# Backend
cd backend
python main.py

# Frontend
npm start
```

## Usage

### 1. Product Extraction

1. Navigate to `/products` in the web interface
2. Upload multiple files or enter chat messages
3. Click "Extract Products" to start processing
4. Monitor the extraction status in real-time
5. Review and edit extracted products

### 2. Training Data Management

1. Navigate to `/training` in the web interface
2. Review extracted products that need verification
3. Edit product information as needed
4. Verify or reject training examples
5. Submit corrections to improve model accuracy

## Product Extraction Patterns

### SKU Patterns

- `ABC-123`, `ABC123` (letters followed by numbers)
- `123-ABC`, `123_ABC` (numbers followed by letters)
- `A12345`, `AB123456` (1-2 letters followed by 4-8 numbers)
- `123456789` (6-12 digit numbers)
- `ABC123`, `ABCD1234` (3-6 letters followed by 2-6 numbers)

### Price Patterns

- `$10.99` (dollar sign with decimal)
- `10.99` (decimal number)
- `USD 10.99` (currency code with amount)
- `Price: $10.99` (labeled price)

### Quantity Patterns

- `10 pcs`, `5 pieces`, `3 units` (number with unit)
- `qty: 10`, `quantity: 5` (labeled quantity)
- `2x3`, `2 x 3` (multiplication format)

## Configuration

### OCR Settings

- **EasyOCR**: Supports multiple languages, configurable confidence thresholds
- **Tesseract**: Fallback OCR with preprocessing for better accuracy
- **Image preprocessing**: Automatic contrast enhancement and noise reduction

### NLP Settings

- **spaCy model**: `en_core_web_sm` for English text processing
- **Entity recognition**: PRODUCT, ORG, WORK_OF_ART entities
- **Noun phrase extraction**: Multi-word product names

### Confidence Scoring

- **Base confidence**: 0.3 for text length > 20 characters
- **SKU bonus**: +0.4 if SKU pattern found
- **Product name bonus**: +0.3 if product name extracted
- **Additional factors**: +0.1 for product-related keywords, +0.1 for numbers

## Troubleshooting

### Common Issues

1. **spaCy model not found**

   ```bash
   python -m spacy download en_core_web_sm
   ```

2. **OCR not working**

   - Ensure Tesseract is installed on your system
   - Check image quality and format support

3. **Database connection errors**

   - Verify PostgreSQL is running
   - Check database credentials in `.env` file

4. **File upload errors**
   - Check file size limits (default: 50MB)
   - Verify file type is supported

### Performance Optimization

1. **Batch processing**: Process multiple files in parallel
2. **Caching**: Cache OCR results for repeated files
3. **Database indexing**: Add indexes on frequently queried columns
4. **Image optimization**: Resize large images before OCR processing

## Future Enhancements

1. **Machine Learning Training**: Implement actual model training with collected data
2. **Custom Pattern Learning**: Learn new SKU/price patterns from user corrections
3. **Multi-language Support**: Add support for other languages
4. **Advanced NLP**: Integrate more sophisticated NLP models
5. **Real-time Processing**: WebSocket support for real-time extraction updates
6. **Export Features**: Export extracted products to CSV/Excel
7. **API Integration**: Connect with external product databases for validation

## API Examples

### Extract Products

```bash
curl -X POST "http://localhost:8000/api/products/extract" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "files=@document1.pdf" \
  -F "files=@document2.jpg" \
  -F "chat_messages=[\"Looking for iPhone 13 Pro Max\", \"Need 5 units of Samsung Galaxy S21\"]" \
  -F "session_name=Mobile Phone Order"
```

### Submit Training Data

```bash
curl -X POST "http://localhost:8000/api/products/train" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": "123e4567-e89b-12d3-a456-426614174000",
    "corrected_name": "iPhone 13 Pro Max 256GB",
    "corrected_sku": "IPH13PM256",
    "corrected_price": 1099.99,
    "corrected_quantity": 5
  }'
```

## Support

For issues or questions about the product extraction system, please check the troubleshooting section above or create an issue in the project repository.
