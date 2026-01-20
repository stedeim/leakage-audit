import Tesseract from 'tesseract.js';
import pdf from 'pdf-parse';
import { StorageService } from './storage.service';

export interface ExtractedText {
  text: string;
  pageCount?: number;
  confidence?: number;
}

export class OCRService {
  /**
   * Extract text from PDF
   */
  static async extractFromPDF(buffer: Buffer): Promise<ExtractedText> {
    try {
      const data = await pdf(buffer);
      return {
        text: data.text,
        pageCount: data.numpages,
        confidence: 100, // PDF text extraction is highly reliable
      };
    } catch (error) {
      console.error('PDF extraction error:', error);
      throw new Error('Failed to extract text from PDF');
    }
  }

  /**
   * Extract text from image using OCR
   */
  static async extractFromImage(buffer: Buffer): Promise<ExtractedText> {
    try {
      const { data } = await Tesseract.recognize(buffer, 'eng', {
        logger: (m) => {
          if (m.status === 'recognizing text') {
            console.log(`OCR Progress: ${Math.round(m.progress * 100)}%`);
          }
        },
      });

      return {
        text: data.text,
        confidence: data.confidence,
      };
    } catch (error) {
      console.error('OCR error:', error);
      throw new Error('Failed to extract text from image');
    }
  }

  /**
   * Extract text from any supported file type
   */
  static async extractText(
    buffer: Buffer,
    mimeType: string
  ): Promise<ExtractedText> {
    if (mimeType === 'application/pdf') {
      return this.extractFromPDF(buffer);
    } else if (mimeType.startsWith('image/')) {
      return this.extractFromImage(buffer);
    } else {
      throw new Error(`Unsupported file type: ${mimeType}`);
    }
  }

  /**
   * Extract structured invoice data from text
   */
  static parseInvoiceText(text: string): {
    invoiceNumber?: string;
    invoiceDate?: string;
    totalAmount?: number;
    vendorName?: string;
    lineItems?: Array<{
      description: string;
      quantity?: number;
      unitRate?: number;
      amount?: number;
    }>;
  } {
    const result: any = {};

    // Extract invoice number
    const invoiceNumberMatch = text.match(
      /invoice\s*(?:number|#|no\.?)?\s*:?\s*([A-Z0-9-]+)/i
    );
    if (invoiceNumberMatch) {
      result.invoiceNumber = invoiceNumberMatch[1];
    }

    // Extract date
    const dateMatch = text.match(
      /(?:invoice\s*)?date\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})/i
    );
    if (dateMatch) {
      result.invoiceDate = dateMatch[1];
    }

    // Extract total amount
    const totalMatch = text.match(
      /total\s*(?:amount)?\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})/i
    );
    if (totalMatch) {
      result.totalAmount = parseFloat(totalMatch[1].replace(/,/g, ''));
    }

    // Extract vendor name (usually at the top)
    const lines = text.split('\n').filter((line) => line.trim());
    if (lines.length > 0) {
      result.vendorName = lines[0].trim();
    }

    // Extract line items (simplified pattern)
    const lineItems: any[] = [];
    const itemRegex = /(.+?)\s+(\d+(?:\.\d+)?)\s+\$?([\d,]+\.?\d{0,2})\s+\$?([\d,]+\.?\d{0,2})/g;
    let match;

    while ((match = itemRegex.exec(text)) !== null) {
      lineItems.push({
        description: match[1].trim(),
        quantity: parseFloat(match[2]),
        unitRate: parseFloat(match[3].replace(/,/g, '')),
        amount: parseFloat(match[4].replace(/,/g, '')),
      });
    }

    if (lineItems.length > 0) {
      result.lineItems = lineItems;
    }

    return result;
  }

  /**
   * Extract contract clauses from text
   */
  static parseContractClauses(text: string): Array<{
    clauseNumber?: string;
    content: string;
    type?: string;
  }> {
    const clauses: any[] = [];
    
    // Split by common clause patterns
    const sections = text.split(/\n(?=\d+\.\s|\d+\.\d+\s|Article\s+\d+|Section\s+\d+)/i);
    
    sections.forEach((section) => {
      const trimmed = section.trim();
      if (trimmed.length < 20) return; // Skip very short sections

      const clauseNumberMatch = trimmed.match(/^(\d+(?:\.\d+)*)\s/);
      const clause: any = {
        content: trimmed,
      };

      if (clauseNumberMatch) {
        clause.clauseNumber = clauseNumberMatch[1];
      }

      // Detect clause type by keywords
      const lowerContent = trimmed.toLowerCase();
      if (lowerContent.includes('rate') || lowerContent.includes('price') || lowerContent.includes('fee')) {
        clause.type = 'Rate';
      } else if (lowerContent.includes('escalat') || lowerContent.includes('increase')) {
        clause.type = 'Escalation';
      } else if (lowerContent.includes('frequency') || lowerContent.includes('schedule') || lowerContent.includes('visit')) {
        clause.type = 'Frequency';
      } else if (lowerContent.includes('emergency') || lowerContent.includes('after hours')) {
        clause.type = 'Emergency';
      }

      clauses.push(clause);
    });

    return clauses;
  }
}
