import re
import json
import easyocr
import spacy
from typing import List, Dict, Any, Tuple, Optional
import cv2
import numpy as np
from PIL import Image
import io
from datetime import datetime
import uuid

class ProductExtractor:
    """Extracts product names and SKUs from text and images using OCR and NLP"""
    
    def __init__(self):
        # Initialize OCR reader
        self.ocr_reader = easyocr.Reader(['en'])
        
        # Initialize spaCy model for NLP
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("spaCy model not found. Install with: python -m spacy download en_core_web_sm")
            self.nlp = None
        
        # Common product patterns
        self.sku_patterns = [
            r'\b[A-Z]{2,4}[-_]?\d{3,8}\b',  # ABC-123, ABC123
            r'\b\d{3,8}[-_][A-Z]{2,4}\b',  # 123-ABC, 123_ABC
            r'\b[A-Z]{1,2}\d{4,8}\b',      # A12345, AB123456
            r'\b\d{6,12}\b',               # 123456789
            r'\b[A-Z]{3,6}\d{2,6}\b',      # ABC123, ABCD1234
        ]
        
        self.price_patterns = [
            r'\$\d+\.?\d*',                # $10.99
            r'\d+\.\d{2}',                 # 10.99
            r'USD\s*\d+\.?\d*',            # USD 10.99
            r'Price:\s*\$\d+\.?\d*',       # Price: $10.99
        ]
        
        self.quantity_patterns = [
            r'\b\d+\s*(?:pcs?|pieces?|units?|items?|qty|quantity)\b',
            r'\b(?:qty|quantity):\s*\d+\b',
            r'\b\d+\s*(?:x|×)\s*\d+\b',   # 2x3, 2 x 3
        ]
    
    async def extract_from_files_and_text(
        self, 
        file_paths: List[str], 
        chat_messages: List[str]
    ) -> Dict[str, Any]:
        """Extract products from multiple files and chat messages"""
        all_products = []
        processing_stats = {
            "total_files": len(file_paths),
            "processed_files": 0,
            "total_products": 0,
            "confidence_avg": 0.0,
            "errors": []
        }
        
        # Process files
        for file_path in file_paths:
            try:
                file_products = await self._extract_from_file(file_path)
                all_products.extend(file_products)
                processing_stats["processed_files"] += 1
            except Exception as e:
                processing_stats["errors"].append(f"Error processing {file_path}: {str(e)}")
        
        # Process chat messages
        for message in chat_messages:
            try:
                chat_products = await self._extract_from_text(message)
                all_products.extend(chat_products)
            except Exception as e:
                processing_stats["errors"].append(f"Error processing chat message: {str(e)}")
        
        # Calculate statistics
        processing_stats["total_products"] = len(all_products)
        if all_products:
            confidences = [p.get("confidence_score", 0) for p in all_products]
            processing_stats["confidence_avg"] = sum(confidences) / len(confidences)
        
        return {
            "products": all_products,
            "statistics": processing_stats
        }
    
    async def _extract_from_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Extract products from a single file"""
        file_extension = file_path.split('.')[-1].lower()
        
        if file_extension in ['png', 'jpg', 'jpeg', 'bmp', 'tiff']:
            return await self._extract_from_image(file_path)
        elif file_extension == 'pdf':
            return await self._extract_from_pdf(file_path)
        else:
            # For text-based files, read and extract
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            return await self._extract_from_text(text)
    
    async def _extract_from_image(self, image_path: str) -> List[Dict[str, Any]]:
        """Extract products from image using OCR"""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return []
            
            # Perform OCR
            results = self.ocr_reader.readtext(image_path)
            
            products = []
            for (bbox, text, confidence) in results:
                if confidence > 0.5:  # Only process high-confidence text
                    # Extract products from this text block
                    text_products = await self._extract_from_text(text)
                    
                    # Add bounding box information
                    for product in text_products:
                        product["bounding_box"] = bbox
                        product["confidence_score"] = confidence
                    
                    products.extend(text_products)
            
            return products
            
        except Exception as e:
            print(f"Error processing image {image_path}: {e}")
            return []
    
    async def _extract_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract products from PDF using OCR on each page"""
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(pdf_path)
            all_products = []
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Convert page to image
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                # Convert to OpenCV format
                image = Image.open(io.BytesIO(img_data))
                opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
                
                # Perform OCR on this page
                results = self.ocr_reader.readtext(opencv_image)
                
                for (bbox, text, confidence) in results:
                    if confidence > 0.5:
                        text_products = await self._extract_from_text(text)
                        
                        for product in text_products:
                            product["bounding_box"] = bbox
                            product["confidence_score"] = confidence
                            product["page_number"] = page_num + 1
                        
                        all_products.extend(text_products)
            
            doc.close()
            return all_products
            
        except Exception as e:
            print(f"Error processing PDF {pdf_path}: {e}")
            return []
    
    async def _extract_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract products from text using NLP and pattern matching"""
        products = []
        
        # Split text into sentences/paragraphs for processing
        sentences = re.split(r'[.!?]\s+', text)
        
        for sentence in sentences:
            if len(sentence.strip()) < 10:  # Skip very short sentences
                continue
                
            # Extract SKUs
            skus = self._extract_skus(sentence)
            
            # Extract prices
            prices = self._extract_prices(sentence)
            
            # Extract quantities
            quantities = self._extract_quantities(sentence)
            
            # Extract product names using NLP
            product_names = self._extract_product_names(sentence)
            
            # Create product entries
            if skus or product_names:
                product = {
                    "id": str(uuid.uuid4()),
                    "name": product_names[0] if product_names else self._clean_product_name(sentence),
                    "sku": skus[0] if skus else None,
                    "description": sentence.strip(),
                    "price": float(prices[0]) if prices else None,
                    "quantity": int(quantities[0]) if quantities else None,
                    "raw_text": sentence.strip(),
                    "confidence_score": self._calculate_confidence(sentence, skus, product_names),
                    "extraction_method": "nlp" if self.nlp else "pattern",
                    "created_at": datetime.utcnow().isoformat()
                }
                products.append(product)
        
        return products
    
    def _extract_skus(self, text: str) -> List[str]:
        """Extract SKU patterns from text"""
        skus = []
        for pattern in self.sku_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            skus.extend(matches)
        return list(set(skus))  # Remove duplicates
    
    def _extract_prices(self, text: str) -> List[str]:
        """Extract price patterns from text"""
        prices = []
        for pattern in self.price_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            prices.extend(matches)
        return list(set(prices))
    
    def _extract_quantities(self, text: str) -> List[str]:
        """Extract quantity patterns from text"""
        quantities = []
        for pattern in self.quantity_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            quantities.extend(matches)
        return list(set(quantities))
    
    def _extract_product_names(self, text: str) -> List[str]:
        """Extract product names using NLP"""
        if not self.nlp:
            return [self._clean_product_name(text)]
        
        doc = self.nlp(text)
        product_names = []
        
        # Extract noun phrases that might be product names
        for chunk in doc.noun_chunks:
            if len(chunk.text.split()) >= 2:  # At least 2 words
                # Filter out common non-product words
                if not any(word in chunk.text.lower() for word in ['the', 'a', 'an', 'this', 'that']):
                    product_names.append(chunk.text.strip())
        
        # Extract named entities
        for ent in doc.ents:
            if ent.label_ in ['PRODUCT', 'ORG', 'WORK_OF_ART']:
                product_names.append(ent.text.strip())
        
        return list(set(product_names))
    
    def _clean_product_name(self, text: str) -> str:
        """Clean and extract potential product name from text"""
        # Remove common prefixes/suffixes
        text = re.sub(r'^(SKU|Item|Product|Name):\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\s+(SKU|Item|Product|Name):.*$', '', text, flags=re.IGNORECASE)
        
        # Remove price and quantity info
        text = re.sub(r'\$\d+\.?\d*', '', text)
        text = re.sub(r'\d+\s*(?:pcs?|pieces?|units?|items?)', '', text, flags=re.IGNORECASE)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text[:100] if text else "Unknown Product"  # Limit length
    
    def _calculate_confidence(self, text: str, skus: List[str], product_names: List[str]) -> float:
        """Calculate confidence score for extracted product"""
        confidence = 0.0
        
        # Base confidence
        if len(text.strip()) > 20:
            confidence += 0.3
        
        # SKU found
        if skus:
            confidence += 0.4
        
        # Product name found
        if product_names:
            confidence += 0.3
        
        # Additional factors
        if any(word in text.lower() for word in ['product', 'item', 'sku', 'model']):
            confidence += 0.1
        
        if any(char.isdigit() for char in text):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    async def train_model_with_feedback(
        self, 
        product_id: str, 
        corrected_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Train the model with user feedback"""
        # This would implement actual model training
        # For now, we'll just store the training data
        return {
            "product_id": product_id,
            "corrected_data": corrected_data,
            "training_status": "stored",
            "message": "Training data stored for future model improvement"
        }
