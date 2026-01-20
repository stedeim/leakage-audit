import os
import json
import re
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
from datetime import datetime, date
import pytesseract
from pdf2image import convert_from_path
from PIL import Image
import pdfplumber
from pypdf import PdfReader
import logging

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Handles OCR, text extraction, and structured data extraction from documents.
    Supports PDFs, images, and DOCX files.
    """
    
    def __init__(self, tesseract_cmd: Optional[str] = None):
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    def process_invoice(self, file_path: str) -> Dict[str, Any]:
        """
        Process an invoice file and extract structured data.
        Returns: {
            'raw_text': str,
            'invoice_number': str,
            'invoice_date': date,
            'total': Decimal,
            'vendor_name': str,
            'line_items': List[Dict],
            ...
        }
        """
        # Extract text
        text = self.extract_text(file_path)
        
        # Parse invoice data
        invoice_data = self._parse_invoice_text(text)
        
        # Extract tables for line items
        tables = self.extract_tables(file_path)
        line_items = self._parse_line_items(tables, text)
        
        invoice_data['raw_text'] = text
        invoice_data['line_items'] = line_items
        invoice_data['extraction_timestamp'] = datetime.utcnow().isoformat()
        
        return invoice_data
    
    def process_contract(self, file_path: str) -> Dict[str, Any]:
        """
        Process a contract file and extract clauses, rates, and metadata.
        """
        # Extract text
        text = self.extract_text(file_path)
        
        # Parse contract metadata
        contract_data = self._parse_contract_metadata(text)
        
        # Extract clauses
        clauses = self._extract_clauses(text)
        
        # Extract rate tables
        tables = self.extract_tables(file_path)
        rate_tables = self._parse_rate_tables(tables)
        
        contract_data['raw_text'] = text
        contract_data['clauses'] = clauses
        contract_data['rate_tables'] = rate_tables
        contract_data['extraction_timestamp'] = datetime.utcnow().isoformat()
        
        return contract_data
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from PDF, image, or document"""
        ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if ext == '.pdf':
                return self._extract_text_from_pdf(file_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']:
                return self._extract_text_from_image(file_path)
            elif ext == '.docx':
                return self._extract_text_from_docx(file_path)
            else:
                logger.warning(f"Unsupported file type: {ext}")
                return ""
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return ""
    
    def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pdfplumber (better for tables)"""
        text = ""
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
            
            # If no text found, try OCR
            if not text.strip():
                text = self._ocr_pdf(file_path)
        except Exception as e:
            logger.error(f"Error with pdfplumber: {e}, trying OCR")
            text = self._ocr_pdf(file_path)
        
        return text
    
    def _ocr_pdf(self, file_path: str) -> str:
        """OCR a PDF file"""
        try:
            images = convert_from_path(file_path)
            text = ""
            for i, image in enumerate(images):
                text += f"--- Page {i+1} ---\n"
                text += pytesseract.image_to_string(image)
                text += "\n\n"
            return text
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return ""
    
    def _extract_text_from_image(self, file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            logger.error(f"Error OCR image: {e}")
            return ""
    
    def _extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX"""
        try:
            from docx import Document
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            logger.error(f"Error extracting from DOCX: {e}")
            return ""
    
    def extract_tables(self, file_path: str) -> List[List[List[str]]]:
        """Extract tables from PDF"""
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext != '.pdf':
            return []
        
        tables = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
        
        return tables
    
    # =========================================================================
    # INVOICE PARSING
    # =========================================================================
    
    def _parse_invoice_text(self, text: str) -> Dict[str, Any]:
        """Parse invoice metadata from text"""
        data = {}
        
        # Invoice number
        inv_match = re.search(r'invoice\s*#?:?\s*(\S+)', text, re.IGNORECASE)
        if inv_match:
            data['invoice_number'] = inv_match.group(1)
        
        # Invoice date
        date_patterns = [
            r'invoice\s*date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
        ]
        for pattern in date_patterns:
            date_match = re.search(pattern, text, re.IGNORECASE)
            if date_match:
                try:
                    date_str = date_match.group(1)
                    data['invoice_date'] = self._parse_date(date_str)
                    break
                except:
                    pass
        
        # Total amount
        total_patterns = [
            r'total:?\s*\$?\s*([\d,]+\.?\d*)',
            r'amount\s*due:?\s*\$?\s*([\d,]+\.?\d*)',
            r'balance:?\s*\$?\s*([\d,]+\.?\d*)'
        ]
        for pattern in total_patterns:
            total_match = re.search(pattern, text, re.IGNORECASE)
            if total_match:
                try:
                    amount_str = total_match.group(1).replace(',', '')
                    data['total'] = Decimal(amount_str)
                    break
                except:
                    pass
        
        # Vendor name (often at the top)
        lines = text.split('\n')
        if lines:
            data['vendor_name'] = lines[0].strip()[:255]
        
        # PO number
        po_match = re.search(r'P\.?O\.?\s*#?:?\s*(\S+)', text, re.IGNORECASE)
        if po_match:
            data['po_number'] = po_match.group(1)
        
        return data
    
    def _parse_line_items(
        self, tables: List[List[List[str]]], text: str
    ) -> List[Dict[str, Any]]:
        """Parse line items from tables"""
        line_items = []
        
        # Try to find line item table
        for table in tables:
            if not table or len(table) < 2:
                continue
            
            # Check if this looks like a line item table
            header = [cell.lower() if cell else "" for cell in table[0]]
            
            # Look for key columns
            has_description = any('description' in h or 'item' in h for h in header)
            has_amount = any('amount' in h or 'total' in h or 'price' in h for h in header)
            
            if has_description and has_amount:
                line_items = self._parse_line_item_table(table)
                break
        
        return line_items
    
    def _parse_line_item_table(self, table: List[List[str]]) -> List[Dict[str, Any]]:
        """Parse a line item table"""
        if not table or len(table) < 2:
            return []
        
        header = [cell.lower() if cell else "" for cell in table[0]]
        
        # Find column indices
        desc_idx = self._find_column_index(header, ['description', 'item', 'service'])
        qty_idx = self._find_column_index(header, ['quantity', 'qty', 'hours'])
        unit_idx = self._find_column_index(header, ['unit', 'rate', 'unit price'])
        amount_idx = self._find_column_index(header, ['amount', 'total', 'price', 'cost'])
        
        line_items = []
        
        for i, row in enumerate(table[1:], start=1):
            if not row or all(not cell for cell in row):
                continue
            
            item = {'line_number': i}
            
            if desc_idx is not None and desc_idx < len(row):
                item['description'] = row[desc_idx]
            
            if qty_idx is not None and qty_idx < len(row):
                try:
                    item['quantity'] = Decimal(str(row[qty_idx]).replace(',', ''))
                except:
                    pass
            
            if unit_idx is not None and unit_idx < len(row):
                try:
                    item['unit_rate'] = Decimal(str(row[unit_idx]).replace('$', '').replace(',', ''))
                except:
                    pass
            
            if amount_idx is not None and amount_idx < len(row):
                try:
                    amount_str = str(row[amount_idx]).replace('$', '').replace(',', '')
                    item['line_amount'] = Decimal(amount_str)
                except:
                    pass
            
            # Only add if we got at least description or amount
            if 'description' in item or 'line_amount' in item:
                line_items.append(item)
        
        return line_items
    
    def _find_column_index(self, header: List[str], keywords: List[str]) -> Optional[int]:
        """Find column index by keywords"""
        for i, col in enumerate(header):
            if any(kw in col for kw in keywords):
                return i
        return None
    
    # =========================================================================
    # CONTRACT PARSING
    # =========================================================================
    
    def _parse_contract_metadata(self, text: str) -> Dict[str, Any]:
        """Parse contract metadata"""
        data = {}
        
        # Effective date
        effective_patterns = [
            r'effective\s*date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'start\s*date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
        ]
        for pattern in effective_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    data['effective_date'] = self._parse_date(match.group(1))
                    break
                except:
                    pass
        
        # Expiration date
        exp_patterns = [
            r'expiration\s*date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'end\s*date:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'term\s*end:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
        ]
        for pattern in exp_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    data['expiration_date'] = self._parse_date(match.group(1))
                    break
                except:
                    pass
        
        # Escalation clause
        if 'escalation' in text.lower() or 'increase' in text.lower():
            esc_match = re.search(r'(\d+\.?\d*)%?\s*annual', text, re.IGNORECASE)
            if esc_match:
                try:
                    data['escalation_percent'] = Decimal(esc_match.group(1))
                except:
                    pass
        
        return data
    
    def _extract_clauses(self, text: str) -> List[Dict[str, Any]]:
        """Extract contract clauses with section numbering"""
        clauses = []
        
        # Simple regex for section numbering (e.g., 1.2.3, Article 5, Section 3.1)
        section_pattern = r'(?:Section|Article)?\s*(\d+(?:\.\d+)*)\s*[:\-]?\s*([^\n]+)'
        
        matches = re.finditer(section_pattern, text, re.IGNORECASE)
        
        for match in matches:
            clause_id = match.group(1)
            section_title = match.group(2).strip()
            start_pos = match.start()
            
            clauses.append({
                'clause_id': clause_id,
                'section_reference': f"Section {clause_id} - {section_title}",
                'start_char': start_pos,
                'clause_type': self._classify_clause(section_title)
            })
        
        return clauses
    
    def _classify_clause(self, title: str) -> str:
        """Classify clause type based on title"""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['pricing', 'rate', 'fee', 'cost', 'payment']):
            return 'pricing'
        elif any(word in title_lower for word in ['frequency', 'schedule', 'visit']):
            return 'frequency'
        elif any(word in title_lower for word in ['emergency', 'urgent', 'after hours']):
            return 'emergency'
        elif any(word in title_lower for word in ['sla', 'service level', 'performance']):
            return 'sla'
        elif any(word in title_lower for word in ['escalation', 'increase', 'adjustment']):
            return 'escalation'
        else:
            return 'general'
    
    def _parse_rate_tables(self, tables: List[List[List[str]]]) -> List[Dict[str, Any]]:
        """Parse rate tables from extracted tables"""
        rate_tables = []
        
        for table in tables:
            if not table or len(table) < 2:
                continue
            
            header = [cell.lower() if cell else "" for cell in table[0]]
            
            # Check if this looks like a rate table
            has_service = any('service' in h or 'description' in h for h in header)
            has_rate = any('rate' in h or 'price' in h or 'cost' in h for h in header)
            
            if has_service and has_rate:
                rates = self._parse_rate_table(table)
                rate_tables.extend(rates)
        
        return rate_tables
    
    def _parse_rate_table(self, table: List[List[str]]) -> List[Dict[str, Any]]:
        """Parse a single rate table"""
        if not table or len(table) < 2:
            return []
        
        header = [cell.lower() if cell else "" for cell in table[0]]
        
        service_idx = self._find_column_index(header, ['service', 'description', 'item'])
        unit_idx = self._find_column_index(header, ['unit', 'uom'])
        rate_idx = self._find_column_index(header, ['rate', 'price', 'cost', 'unit price'])
        
        rates = []
        
        for row in table[1:]:
            if not row or all(not cell for cell in row):
                continue
            
            rate = {}
            
            if service_idx is not None and service_idx < len(row):
                rate['service_description'] = row[service_idx]
            
            if unit_idx is not None and unit_idx < len(row):
                rate['unit'] = row[unit_idx]
            
            if rate_idx is not None and rate_idx < len(row):
                try:
                    rate_str = str(row[rate_idx]).replace('$', '').replace(',', '')
                    rate['unit_rate'] = Decimal(rate_str)
                except:
                    pass
            
            if 'service_description' in rate and 'unit_rate' in rate:
                rates.append(rate)
        
        return rates
    
    # =========================================================================
    # HELPERS
    # =========================================================================
    
    def _parse_date(self, date_str: str) -> date:
        """Parse date string in various formats"""
        # Remove common date separators and try different formats
        for fmt in ['%m/%d/%Y', '%m-%d-%Y', '%m/%d/%y', '%m-%d-%y', 
                    '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y']:
            try:
                return datetime.strptime(date_str, fmt).date()
            except:
                continue
        
        raise ValueError(f"Could not parse date: {date_str}")


# Initialize the global document processor
document_processor = DocumentProcessor()
