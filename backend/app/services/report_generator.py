from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image as RLImage
)
from reportlab.lib import colors
from typing import List, Dict, Any
from datetime import datetime
from decimal import Decimal
import os
import logging

logger = logging.getLogger(__name__)


class DisputePacketGenerator:
    """
    Generates professional PDF dispute packets for vendor overbilling findings.
    """
    
    def __init__(self, output_dir: str = "/tmp/dispute-packets"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Add custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=12,
            alignment=TA_CENTER
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#333333'),
            spaceAfter=6,
            spaceBefore=12
        ))
        
        self.styles.add(ParagraphStyle(
            name='Highlight',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#d9534f'),
            leftIndent=20
        ))
    
    def generate_finding_packet(
        self, finding: Dict[str, Any], invoice: Dict[str, Any],
        contract: Dict[str, Any], vendor: Dict[str, Any]
    ) -> str:
        """Generate a dispute packet for a single finding"""
        
        filename = f"dispute_{finding['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        story = []
        
        # Title page
        story.extend(self._build_title_page(finding, vendor))
        
        # Executive Summary
        story.extend(self._build_executive_summary(finding))
        
        # Finding Details
        story.extend(self._build_finding_details(finding, invoice, contract))
        
        # Evidence Section
        story.extend(self._build_evidence_section(finding, invoice, contract))
        
        # Calculation Details
        story.extend(self._build_calculation_section(finding))
        
        # Recommended Action
        story.extend(self._build_action_section(finding))
        
        # Appendices
        story.extend(self._build_appendices(invoice, contract))
        
        # Build PDF
        try:
            doc.build(story)
            logger.info(f"Generated dispute packet: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            raise
    
    def generate_vendor_packet(
        self, vendor: Dict[str, Any], findings: List[Dict[str, Any]],
        invoices: List[Dict[str, Any]], contracts: List[Dict[str, Any]]
    ) -> str:
        """Generate a comprehensive packet for all findings for a vendor"""
        
        filename = f"vendor_dispute_{vendor['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        story = []
        
        # Cover page
        story.append(Paragraph(
            f"Vendor Audit Report: {vendor['name']}",
            self.styles['CustomTitle']
        ))
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y')}",
            self.styles['Normal']
        ))
        story.append(PageBreak())
        
        # Summary
        total_amount = sum(Decimal(str(f.get('amount', 0))) for f in findings)
        
        summary_data = [
            ['Total Findings', str(len(findings))],
            ['Total Amount at Issue', f"${total_amount:,.2f}"],
            ['Vendor', vendor['name']],
            ['Review Period', self._get_date_range(invoices)]
        ]
        
        story.append(Paragraph("Summary", self.styles['SectionHeader']))
        summary_table = Table(summary_data, colWidths=[3*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f5f5f5')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('PADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(summary_table)
        story.append(PageBreak())
        
        # Individual findings
        for i, finding in enumerate(findings, 1):
            story.append(Paragraph(
                f"Finding #{i}: {finding.get('title', 'Untitled')}",
                self.styles['SectionHeader']
            ))
            
            # Create mini-summary for each finding
            invoice = next((inv for inv in invoices if inv['id'] == finding.get('invoice_id')), {})
            
            story.extend(self._build_finding_details(finding, invoice, {}))
            story.append(PageBreak())
        
        doc.build(story)
        return filepath
    
    def _build_title_page(self, finding: Dict[str, Any], vendor: Dict[str, Any]) -> List:
        """Build title page"""
        elements = []
        
        elements.append(Paragraph(
            "Vendor Overbilling Dispute Notice",
            self.styles['CustomTitle']
        ))
        elements.append(Spacer(1, 0.5*inch))
        
        elements.append(Paragraph(f"<b>Vendor:</b> {vendor.get('name', 'Unknown')}", self.styles['Normal']))
        elements.append(Paragraph(f"<b>Finding ID:</b> {finding.get('id', 'N/A')}", self.styles['Normal']))
        elements.append(Paragraph(f"<b>Issue Type:</b> {finding.get('finding_type', 'N/A')}", self.styles['Normal']))
        elements.append(Paragraph(f"<b>Amount:</b> ${Decimal(str(finding.get('amount', 0))):,.2f}", self.styles['Highlight']))
        elements.append(Spacer(1, 0.3*inch))
        
        elements.append(Paragraph(
            f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            self.styles['Normal']
        ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _build_executive_summary(self, finding: Dict[str, Any]) -> List:
        """Build executive summary section"""
        elements = []
        
        elements.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.1*inch))
        
        summary_text = f"""
        Our audit has identified a discrepancy in invoice charges amounting to 
        <b>${Decimal(str(finding.get('amount', 0))):,.2f}</b>. This finding is classified as 
        <b>{finding.get('finding_type', 'unspecified').replace('_', ' ').title()}</b> 
        with a <b>{finding.get('severity', 'MEDIUM').upper()}</b> severity level.
        """
        
        elements.append(Paragraph(summary_text, self.styles['Normal']))
        elements.append(Spacer(1, 0.1*inch))
        
        if finding.get('description'):
            elements.append(Paragraph(finding['description'], self.styles['Normal']))
        
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_finding_details(
        self, finding: Dict[str, Any], invoice: Dict[str, Any], contract: Dict[str, Any]
    ) -> List:
        """Build finding details section"""
        elements = []
        
        elements.append(Paragraph("Finding Details", self.styles['SectionHeader']))
        
        details_data = [
            ['Type', finding.get('finding_type', 'N/A').replace('_', ' ').title()],
            ['Severity', finding.get('severity', 'N/A').upper()],
            ['Confidence', f"{finding.get('confidence_score', 0)}%"],
            ['Invoice Number', invoice.get('invoice_number', 'N/A')],
            ['Invoice Date', str(invoice.get('invoice_date', 'N/A'))],
            ['Amount at Issue', f"${Decimal(str(finding.get('amount', 0))):,.2f}"],
        ]
        
        if finding.get('recurring'):
            annualized = finding.get('annualized_amount', 0)
            details_data.append(['Annualized Impact', f"${Decimal(str(annualized)):,.2f}"])
        
        details_table = Table(details_data, colWidths=[2.5*inch, 3.5*inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e8e8e8')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        elements.append(details_table)
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_evidence_section(
        self, finding: Dict[str, Any], invoice: Dict[str, Any], contract: Dict[str, Any]
    ) -> List:
        """Build evidence section"""
        elements = []
        
        elements.append(Paragraph("Supporting Evidence", self.styles['SectionHeader']))
        elements.append(Spacer(1, 0.1*inch))
        
        # Contract reference
        if contract:
            elements.append(Paragraph("<b>Contract Reference:</b>", self.styles['Normal']))
            elements.append(Paragraph(
                f"Contract #{contract.get('contract_number', 'N/A')} - {contract.get('title', 'Untitled')}",
                self.styles['Normal']
            ))
            elements.append(Spacer(1, 0.1*inch))
        
        # Evidence items
        evidence_items = finding.get('evidence_items', [])
        if evidence_items:
            for item in evidence_items:
                elements.append(Paragraph(
                    f"<b>{item.get('title', 'Evidence')}:</b>",
                    self.styles['Normal']
                ))
                if item.get('content'):
                    elements.append(Paragraph(item['content'], self.styles['Normal']))
                elements.append(Spacer(1, 0.1*inch))
        
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_calculation_section(self, finding: Dict[str, Any]) -> List:
        """Build calculation details section"""
        elements = []
        
        elements.append(Paragraph("Calculation Details", self.styles['SectionHeader']))
        
        calc_details = finding.get('calculation_details', {})
        
        if calc_details:
            calc_data = []
            
            # Build table based on calculation details
            for key, value in calc_details.items():
                display_key = key.replace('_', ' ').title()
                
                if isinstance(value, (int, float, Decimal)):
                    if 'amount' in key or 'rate' in key or 'total' in key:
                        display_value = f"${Decimal(str(value)):,.2f}"
                    elif 'percent' in key:
                        display_value = f"{value:.2f}%"
                    else:
                        display_value = str(value)
                else:
                    display_value = str(value)
                
                calc_data.append([display_key, display_value])
            
            calc_table = Table(calc_data, colWidths=[3*inch, 3*inch])
            calc_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('PADDING', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            
            elements.append(calc_table)
        else:
            elements.append(Paragraph("No detailed calculations available.", self.styles['Normal']))
        
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_action_section(self, finding: Dict[str, Any]) -> List:
        """Build recommended action section"""
        elements = []
        
        elements.append(Paragraph("Recommended Action", self.styles['SectionHeader']))
        
        action = finding.get('recommended_action', 'No action specified')
        elements.append(Paragraph(action, self.styles['Normal']))
        
        # Add suggested communication template
        elements.append(Spacer(1, 0.2*inch))
        elements.append(Paragraph("<b>Suggested Communication:</b>", self.styles['Normal']))
        
        template = f"""
        Dear Vendor,
        
        We have identified a discrepancy in invoice #{finding.get('invoice_id', 'XXX')} 
        amounting to ${Decimal(str(finding.get('amount', 0))):,.2f}. 
        
        {finding.get('description', 'Please review the attached documentation.')}
        
        We request that you review this matter and issue a credit or provide supporting 
        documentation within 15 business days.
        
        Please contact us if you have any questions.
        """
        
        elements.append(Paragraph(template, self.styles['Normal']))
        elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _build_appendices(self, invoice: Dict[str, Any], contract: Dict[str, Any]) -> List:
        """Build appendices section"""
        elements = []
        
        elements.append(PageBreak())
        elements.append(Paragraph("Appendices", self.styles['SectionHeader']))
        
        # Invoice details
        if invoice:
            elements.append(Paragraph("<b>Appendix A: Invoice Details</b>", self.styles['Normal']))
            elements.append(Spacer(1, 0.1*inch))
            
            inv_data = [
                ['Invoice Number', invoice.get('invoice_number', 'N/A')],
                ['Date', str(invoice.get('invoice_date', 'N/A'))],
                ['Total', f"${Decimal(str(invoice.get('total', 0))):,.2f}"],
            ]
            
            if invoice.get('service_period_start'):
                inv_data.append([
                    'Service Period',
                    f"{invoice.get('service_period_start')} to {invoice.get('service_period_end')}"
                ])
            
            inv_table = Table(inv_data)
            inv_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('PADDING', (0, 0), (-1, -1), 6)
            ]))
            elements.append(inv_table)
        
        return elements
    
    def _get_date_range(self, invoices: List[Dict[str, Any]]) -> str:
        """Get date range from list of invoices"""
        if not invoices:
            return "N/A"
        
        dates = [inv.get('invoice_date') for inv in invoices if inv.get('invoice_date')]
        if not dates:
            return "N/A"
        
        min_date = min(dates)
        max_date = max(dates)
        
        return f"{min_date} to {max_date}"


# Global instance
dispute_packet_generator = DisputePacketGenerator()
