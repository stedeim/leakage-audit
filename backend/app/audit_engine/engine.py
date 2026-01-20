from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal
from datetime import date, datetime
from sqlalchemy.orm import Session
from app.models import (
    Invoice, InvoiceLineItem, Contract, ContractRateTable, 
    ContractClause, Finding, FindingEvidence, Vendor, Property,
    FindingType, FindingSeverity, FindingStatus
)
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class AuditEngine:
    """
    Core audit engine that runs detection rules on invoices against contracts.
    Each rule produces findings with evidence and calculations.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.tolerance_percent = settings.RATE_MISMATCH_TOLERANCE_PERCENT
        self.tolerance_amount = settings.RATE_MISMATCH_TOLERANCE_AMOUNT
    
    def run_all_audits(self, invoice_id: int) -> List[Finding]:
        """Run all audit rules on an invoice and return findings"""
        invoice = self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
        if not invoice:
            raise ValueError(f"Invoice {invoice_id} not found")
        
        findings = []
        
        # Get applicable contract(s)
        contracts = self._get_applicable_contracts(invoice)
        
        # Run each audit rule
        findings.extend(self._check_rate_mismatch(invoice, contracts))
        findings.extend(self._check_unauthorized_escalation(invoice, contracts))
        findings.extend(self._check_duplicate_invoice(invoice))
        findings.extend(self._check_duplicate_lines(invoice))
        findings.extend(self._check_frequency_compliance(invoice, contracts))
        findings.extend(self._check_emergency_misclassification(invoice, contracts))
        
        # Save findings to database
        for finding in findings:
            self.db.add(finding)
        
        self.db.commit()
        
        return findings
    
    def _get_applicable_contracts(self, invoice: Invoice) -> List[Contract]:
        """Find contracts that apply to this invoice"""
        query = self.db.query(Contract).filter(
            Contract.organization_id == invoice.organization_id,
            Contract.vendor_id == invoice.vendor_id,
            Contract.status == "active"
        )
        
        # Filter by property if specified
        if invoice.property_id:
            query = query.filter(
                (Contract.property_id == invoice.property_id) | 
                (Contract.property_id == None)  # Portfolio-wide contracts
            )
        
        # Filter by effective dates
        if invoice.invoice_date:
            query = query.filter(
                Contract.effective_date <= invoice.invoice_date,
                (Contract.expiration_date >= invoice.invoice_date) | 
                (Contract.expiration_date == None)
            )
        
        return query.all()
    
    # =========================================================================
    # RULE 1: RATE MISMATCH
    # =========================================================================
    
    def _check_rate_mismatch(self, invoice: Invoice, contracts: List[Contract]) -> List[Finding]:
        """Compare invoice line rates against contracted rates"""
        findings = []
        
        if not contracts:
            return findings
        
        for contract in contracts:
            for line_item in invoice.line_items:
                expected_charge = self._calculate_expected_charge(
                    line_item, contract, invoice.invoice_date
                )
                
                if expected_charge is None:
                    continue  # No matching rate found
                
                variance = float(line_item.line_amount) - expected_charge
                variance_percent = abs(variance / expected_charge * 100) if expected_charge > 0 else 0
                
                # Check if variance exceeds tolerance
                if abs(variance) > self.tolerance_amount and variance_percent > self.tolerance_percent:
                    finding = self._create_rate_mismatch_finding(
                        invoice, line_item, contract, expected_charge, variance
                    )
                    findings.append(finding)
        
        return findings
    
    def _calculate_expected_charge(
        self, line_item: InvoiceLineItem, contract: Contract, invoice_date: date
    ) -> Optional[float]:
        """Calculate what the charge should be based on contract rates"""
        
        # Find matching rate table entry
        rate_entry = self.db.query(ContractRateTable).filter(
            ContractRateTable.contract_id == contract.id,
            ContractRateTable.unit == line_item.unit,
        ).filter(
            (ContractRateTable.effective_from == None) | 
            (ContractRateTable.effective_from <= invoice_date)
        ).filter(
            (ContractRateTable.effective_to == None) | 
            (ContractRateTable.effective_to >= invoice_date)
        ).first()
        
        if not rate_entry:
            # Try fuzzy matching on service description
            rate_entry = self._fuzzy_match_rate(line_item, contract)
        
        if not rate_entry:
            return None
        
        # Calculate expected charge
        if line_item.quantity:
            expected = float(rate_entry.unit_rate) * float(line_item.quantity)
        else:
            expected = float(rate_entry.unit_rate)
        
        return expected
    
    def _fuzzy_match_rate(
        self, line_item: InvoiceLineItem, contract: Contract
    ) -> Optional[ContractRateTable]:
        """Attempt fuzzy matching on service descriptions"""
        from fuzzywuzzy import fuzz
        
        rates = self.db.query(ContractRateTable).filter(
            ContractRateTable.contract_id == contract.id
        ).all()
        
        best_match = None
        best_score = 0
        
        for rate in rates:
            if not rate.service_description or not line_item.description:
                continue
            
            score = fuzz.token_set_ratio(
                rate.service_description.lower(),
                line_item.description.lower()
            )
            
            if score > best_score and score > 70:  # 70% similarity threshold
                best_score = score
                best_match = rate
        
        return best_match
    
    def _create_rate_mismatch_finding(
        self, invoice: Invoice, line_item: InvoiceLineItem, 
        contract: Contract, expected_charge: float, variance: float
    ) -> Finding:
        """Create a rate mismatch finding with evidence"""
        
        severity = self._calculate_severity(abs(variance))
        
        finding = Finding(
            organization_id=invoice.organization_id,
            invoice_id=invoice.id,
            contract_id=contract.id,
            vendor_id=invoice.vendor_id,
            property_id=invoice.property_id,
            finding_type=FindingType.RATE_MISMATCH,
            severity=severity,
            status=FindingStatus.NEW,
            confidence_score=85,
            amount=Decimal(str(abs(variance))),
            recurring=False,
            title=f"Rate mismatch: ${abs(variance):.2f} {'over' if variance > 0 else 'under'}charge",
            description=f"Invoice line '{line_item.description}' charged at ${line_item.unit_rate}/{line_item.unit}, "
                       f"contract rate is ${expected_charge/float(line_item.quantity if line_item.quantity else 1):.2f}/{line_item.unit}",
            calculation_details={
                "billed_quantity": float(line_item.quantity) if line_item.quantity else None,
                "billed_unit_rate": float(line_item.unit_rate) if line_item.unit_rate else None,
                "billed_amount": float(line_item.line_amount),
                "expected_amount": expected_charge,
                "variance": variance,
                "variance_percent": (variance / expected_charge * 100) if expected_charge > 0 else 0,
                "unit": line_item.unit
            },
            recommended_action="Request credit or rate correction" if variance > 0 else "Verify contract terms"
        )
        
        return finding
    
    # =========================================================================
    # RULE 2: UNAUTHORIZED ESCALATION
    # =========================================================================
    
    def _check_unauthorized_escalation(
        self, invoice: Invoice, contracts: List[Contract]
    ) -> List[Finding]:
        """Detect price increases beyond allowed escalation"""
        findings = []
        
        for contract in contracts:
            if not contract.escalation_percent:
                continue
            
            # Find historical invoices for comparison
            previous_invoices = self.db.query(Invoice).filter(
                Invoice.organization_id == invoice.organization_id,
                Invoice.vendor_id == invoice.vendor_id,
                Invoice.invoice_date < invoice.invoice_date,
                Invoice.invoice_date >= contract.effective_date
            ).order_by(Invoice.invoice_date.desc()).limit(3).all()
            
            if not previous_invoices:
                continue
            
            for line_item in invoice.line_items:
                for prev_invoice in previous_invoices:
                    for prev_line in prev_invoice.line_items:
                        if self._are_similar_services(line_item, prev_line):
                            escalation_finding = self._check_escalation_limit(
                                invoice, line_item, prev_invoice, prev_line, contract
                            )
                            if escalation_finding:
                                findings.append(escalation_finding)
                            break
        
        return findings
    
    def _are_similar_services(
        self, line1: InvoiceLineItem, line2: InvoiceLineItem
    ) -> bool:
        """Check if two line items are for the same service"""
        from fuzzywuzzy import fuzz
        
        if line1.service_code and line2.service_code:
            return line1.service_code == line2.service_code
        
        if line1.description and line2.description:
            similarity = fuzz.token_set_ratio(
                line1.description.lower(),
                line2.description.lower()
            )
            return similarity > 80
        
        return False
    
    def _check_escalation_limit(
        self, invoice: Invoice, line_item: InvoiceLineItem,
        prev_invoice: Invoice, prev_line: InvoiceLineItem,
        contract: Contract
    ) -> Optional[Finding]:
        """Check if rate increase exceeds allowed escalation"""
        
        if not line_item.unit_rate or not prev_line.unit_rate:
            return None
        
        # Calculate time difference in years
        days_diff = (invoice.invoice_date - prev_invoice.invoice_date).days
        years_diff = days_diff / 365.25
        
        # Calculate allowed escalation
        allowed_escalation_percent = float(contract.escalation_percent) * years_diff
        
        # Calculate actual escalation
        actual_increase = float(line_item.unit_rate) - float(prev_line.unit_rate)
        actual_percent = (actual_increase / float(prev_line.unit_rate)) * 100
        
        # Check if exceeds allowed
        if actual_percent > allowed_escalation_percent + 0.5:  # 0.5% tolerance
            variance = float(line_item.line_amount) * (
                (actual_percent - allowed_escalation_percent) / 100
            )
            
            finding = Finding(
                organization_id=invoice.organization_id,
                invoice_id=invoice.id,
                contract_id=contract.id,
                vendor_id=invoice.vendor_id,
                property_id=invoice.property_id,
                finding_type=FindingType.UNAUTHORIZED_ESCALATION,
                severity=FindingSeverity.HIGH,
                status=FindingStatus.NEW,
                confidence_score=75,
                amount=Decimal(str(abs(variance))),
                recurring=True,
                annualized_amount=Decimal(str(abs(variance) * 12)),  # Assume monthly
                title=f"Unauthorized price escalation: {actual_percent:.1f}% increase",
                description=f"Rate increased from ${prev_line.unit_rate} to ${line_item.unit_rate} "
                           f"({actual_percent:.1f}%), exceeds allowed {allowed_escalation_percent:.1f}%",
                calculation_details={
                    "previous_rate": float(prev_line.unit_rate),
                    "current_rate": float(line_item.unit_rate),
                    "actual_increase_percent": actual_percent,
                    "allowed_escalation_percent": allowed_escalation_percent,
                    "excess_percent": actual_percent - allowed_escalation_percent,
                    "time_period_years": years_diff
                },
                recommended_action="Request documentation of approved rate increase or rate correction",
                needs_evidence=True,
                evidence_description="Approved amendment or rate increase notification"
            )
            
            return finding
        
        return None
    
    # =========================================================================
    # RULE 3: DUPLICATE DETECTION
    # =========================================================================
    
    def _check_duplicate_invoice(self, invoice: Invoice) -> List[Finding]:
        """Detect duplicate invoices"""
        findings = []
        
        # Exact match
        exact_duplicates = self.db.query(Invoice).filter(
            Invoice.organization_id == invoice.organization_id,
            Invoice.vendor_id == invoice.vendor_id,
            Invoice.invoice_number == invoice.invoice_number,
            Invoice.id != invoice.id
        ).all()
        
        for dup in exact_duplicates:
            finding = Finding(
                organization_id=invoice.organization_id,
                invoice_id=invoice.id,
                vendor_id=invoice.vendor_id,
                property_id=invoice.property_id,
                finding_type=FindingType.DUPLICATE_INVOICE,
                severity=FindingSeverity.CRITICAL,
                status=FindingStatus.NEW,
                confidence_score=100,
                amount=invoice.total,
                recurring=False,
                title=f"Duplicate invoice: {invoice.invoice_number}",
                description=f"Exact duplicate of invoice ID {dup.id} dated {dup.invoice_date}",
                calculation_details={
                    "duplicate_invoice_id": dup.id,
                    "duplicate_invoice_date": str(dup.invoice_date),
                    "match_type": "exact"
                },
                recommended_action="Reject duplicate invoice"
            )
            findings.append(finding)
        
        # Fuzzy match (same vendor, similar amount, overlapping period)
        if invoice.service_period_start and invoice.service_period_end:
            fuzzy_duplicates = self.db.query(Invoice).filter(
                Invoice.organization_id == invoice.organization_id,
                Invoice.vendor_id == invoice.vendor_id,
                Invoice.id != invoice.id,
                Invoice.service_period_start.isnot(None),
                Invoice.total.between(
                    invoice.total * Decimal('0.95'),
                    invoice.total * Decimal('1.05')
                )
            ).all()
            
            for dup in fuzzy_duplicates:
                if self._periods_overlap(
                    invoice.service_period_start, invoice.service_period_end,
                    dup.service_period_start, dup.service_period_end
                ):
                    finding = Finding(
                        organization_id=invoice.organization_id,
                        invoice_id=invoice.id,
                        vendor_id=invoice.vendor_id,
                        property_id=invoice.property_id,
                        finding_type=FindingType.DUPLICATE_INVOICE,
                        severity=FindingSeverity.HIGH,
                        status=FindingStatus.NEW,
                        confidence_score=70,
                        amount=invoice.total,
                        recurring=False,
                        title=f"Possible duplicate invoice",
                        description=f"Similar to invoice ID {dup.id}: same period, similar amount",
                        calculation_details={
                            "duplicate_invoice_id": dup.id,
                            "duplicate_invoice_date": str(dup.invoice_date),
                            "match_type": "fuzzy",
                            "amount_difference": float(invoice.total - dup.total)
                        },
                        recommended_action="Review for potential duplicate",
                        needs_evidence=True,
                        evidence_description="Confirmation that both invoices are valid"
                    )
                    findings.append(finding)
        
        return findings
    
    def _check_duplicate_lines(self, invoice: Invoice) -> List[Finding]:
        """Detect duplicate line items within an invoice"""
        findings = []
        
        lines = invoice.line_items
        for i, line1 in enumerate(lines):
            for line2 in lines[i+1:]:
                if self._are_duplicate_lines(line1, line2):
                    finding = Finding(
                        organization_id=invoice.organization_id,
                        invoice_id=invoice.id,
                        vendor_id=invoice.vendor_id,
                        property_id=invoice.property_id,
                        finding_type=FindingType.DUPLICATE_LINE,
                        severity=FindingSeverity.MEDIUM,
                        status=FindingStatus.NEW,
                        confidence_score=80,
                        amount=min(line1.line_amount, line2.line_amount),
                        recurring=False,
                        title=f"Duplicate line item",
                        description=f"Lines {line1.line_number} and {line2.line_number} appear to be duplicates",
                        calculation_details={
                            "line1_id": line1.id,
                            "line2_id": line2.id,
                            "line1_description": line1.description,
                            "line2_description": line2.description
                        },
                        recommended_action="Request credit for duplicate charge"
                    )
                    findings.append(finding)
        
        return findings
    
    def _are_duplicate_lines(
        self, line1: InvoiceLineItem, line2: InvoiceLineItem
    ) -> bool:
        """Check if two line items are duplicates"""
        from fuzzywuzzy import fuzz
        
        # Same amount is a strong indicator
        if line1.line_amount == line2.line_amount:
            if line1.description and line2.description:
                similarity = fuzz.token_set_ratio(
                    line1.description.lower(),
                    line2.description.lower()
                )
                if similarity > 85:
                    return True
        
        return False
    
    def _periods_overlap(
        self, start1: date, end1: date, start2: date, end2: date
    ) -> bool:
        """Check if two date periods overlap"""
        return start1 <= end2 and start2 <= end1
    
    # =========================================================================
    # RULE 4: FREQUENCY COMPLIANCE
    # =========================================================================
    
    def _check_frequency_compliance(
        self, invoice: Invoice, contracts: List[Contract]
    ) -> List[Finding]:
        """Check if service frequency matches contract requirements"""
        findings = []
        
        for contract in contracts:
            # Look for frequency clauses
            frequency_clauses = self.db.query(ContractClause).filter(
                ContractClause.contract_id == contract.id,
                ContractClause.clause_type == "frequency"
            ).all()
            
            if not frequency_clauses:
                continue
            
            for clause in frequency_clauses:
                if not clause.parsed_data:
                    continue
                
                # Extract frequency requirements
                freq_data = clause.parsed_data
                min_visits = freq_data.get("min_visits")
                frequency_unit = freq_data.get("unit")  # per_week, per_month
                
                if not min_visits or not frequency_unit:
                    continue
                
                # Check invoice claims
                # This is simplified - in production, would need more sophisticated parsing
                finding = self._check_visit_frequency(
                    invoice, contract, clause, min_visits, frequency_unit
                )
                if finding:
                    findings.append(finding)
        
        return findings
    
    def _check_visit_frequency(
        self, invoice: Invoice, contract: Contract, clause: ContractClause,
        min_visits: int, frequency_unit: str
    ) -> Optional[Finding]:
        """Check if invoice meets minimum visit requirements"""
        
        # This is a placeholder - actual implementation would parse invoice descriptions
        # and compare against contract requirements
        
        # For MVP, we mark as "needs validation" if we can't determine automatically
        finding = Finding(
            organization_id=invoice.organization_id,
            invoice_id=invoice.id,
            contract_id=contract.id,
            vendor_id=invoice.vendor_id,
            property_id=invoice.property_id,
            finding_type=FindingType.FREQUENCY_NONCOMPLIANCE,
            severity=FindingSeverity.MEDIUM,
            status=FindingStatus.NEW,
            confidence_score=50,
            amount=Decimal("0"),  # Would be calculated based on missed visits
            recurring=True,
            title=f"Frequency compliance check required",
            description=f"Contract requires minimum {min_visits} visits {frequency_unit}. Manual verification needed.",
            calculation_details={
                "required_min_visits": min_visits,
                "frequency_unit": frequency_unit,
                "clause_reference": clause.section_reference
            },
            recommended_action="Verify service logs match contract frequency",
            needs_evidence=True,
            evidence_description="Service logs or visit reports for verification"
        )
        
        return finding
    
    # =========================================================================
    # RULE 5: EMERGENCY MISCLASSIFICATION
    # =========================================================================
    
    def _check_emergency_misclassification(
        self, invoice: Invoice, contracts: List[Contract]
    ) -> List[Finding]:
        """Check for misclassified emergency charges"""
        findings = []
        
        emergency_keywords = [
            'emergency', 'urgent', 'after hours', 'overtime', 
            'weekend', 'holiday', 'emergency call', 'emergency service'
        ]
        
        for contract in contracts:
            # Get emergency rate definitions
            emergency_rates = self.db.query(ContractRateTable).filter(
                ContractRateTable.contract_id == contract.id,
                (ContractRateTable.is_emergency_rate == True) | 
                (ContractRateTable.is_after_hours_rate == True)
            ).all()
            
            if not emergency_rates:
                continue
            
            for line_item in invoice.line_items:
                if not line_item.description:
                    continue
                
                # Check if description mentions emergency
                desc_lower = line_item.description.lower()
                has_emergency_keyword = any(kw in desc_lower for kw in emergency_keywords)
                
                if has_emergency_keyword:
                    # Verify rate is appropriate
                    finding = self._verify_emergency_rate(
                        invoice, line_item, contract, emergency_rates
                    )
                    if finding:
                        findings.append(finding)
        
        return findings
    
    def _verify_emergency_rate(
        self, invoice: Invoice, line_item: InvoiceLineItem,
        contract: Contract, emergency_rates: List[ContractRateTable]
    ) -> Optional[Finding]:
        """Verify if emergency rate is justified"""
        
        # This is simplified - would need work order data, timestamps, etc.
        finding = Finding(
            organization_id=invoice.organization_id,
            invoice_id=invoice.id,
            contract_id=contract.id,
            vendor_id=invoice.vendor_id,
            property_id=invoice.property_id,
            finding_type=FindingType.EMERGENCY_MISCLASSIFICATION,
            severity=FindingSeverity.MEDIUM,
            status=FindingStatus.NEW,
            confidence_score=60,
            amount=Decimal("0"),  # Would calculate difference between emergency and regular rate
            recurring=False,
            title=f"Emergency charge requires verification",
            description=f"Line item '{line_item.description}' charged as emergency. Verification needed.",
            calculation_details={
                "line_description": line_item.description,
                "charged_rate": float(line_item.unit_rate) if line_item.unit_rate else None
            },
            recommended_action="Verify work order and timestamp to confirm emergency classification",
            needs_evidence=True,
            evidence_description="Work order with timestamp showing after-hours or emergency nature"
        )
        
        return finding
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _calculate_severity(self, amount: float) -> FindingSeverity:
        """Calculate severity based on dollar amount"""
        if amount >= 1000:
            return FindingSeverity.CRITICAL
        elif amount >= 500:
            return FindingSeverity.HIGH
        elif amount >= 100:
            return FindingSeverity.MEDIUM
        else:
            return FindingSeverity.LOW
