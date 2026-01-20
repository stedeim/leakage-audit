from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, 
    ForeignKey, JSON, Enum, Numeric, Date, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from app.database import Base


# ============================================================================
# ENUMS
# ============================================================================

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    OWNER = "owner"
    ASSET_MANAGER = "asset_manager"
    PROPERTY_MANAGER = "property_manager"
    AP_CLERK = "ap_clerk"
    VIEWER = "viewer"


class FindingType(str, enum.Enum):
    RATE_MISMATCH = "rate_mismatch"
    UNAUTHORIZED_ESCALATION = "unauthorized_escalation"
    DUPLICATE_INVOICE = "duplicate_invoice"
    DUPLICATE_LINE = "duplicate_line"
    FREQUENCY_NONCOMPLIANCE = "frequency_noncompliance"
    EMERGENCY_MISCLASSIFICATION = "emergency_misclassification"
    AUTO_RENEWAL_RISK = "auto_renewal_risk"


class FindingStatus(str, enum.Enum):
    NEW = "new"
    UNDER_REVIEW = "under_review"
    CLIENT_APPROVED = "client_approved"
    CLIENT_REJECTED = "client_rejected"
    DISPUTED = "disputed"
    RESOLVED = "resolved"


class FindingSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContractStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    EXPIRED = "expired"
    TERMINATED = "terminated"


# ============================================================================
# BASE MIXINS
# ============================================================================

class TimestampMixin:
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


# ============================================================================
# CORE ENTITIES
# ============================================================================

class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    active = Column(Boolean, default=True)
    
    # Settings
    settings = Column(JSON, default={})
    
    # Relationships
    users = relationship("User", back_populates="organization")
    portfolios = relationship("Portfolio", back_populates="organization")
    vendors = relationship("Vendor", back_populates="organization")
    billing_plan = relationship("BillingPlan", back_populates="organization", uselist=False)
    audit_logs = relationship("AuditLog", back_populates="organization")


class User(Base, TimestampMixin):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(Enum(UserRole), nullable=False)
    active = Column(Boolean, default=True)
    last_login = Column(DateTime(timezone=True))
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    approvals = relationship("Approval", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")


class Portfolio(Base, TimestampMixin):
    __tablename__ = "portfolios"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Relationships
    organization = relationship("Organization", back_populates="portfolios")
    properties = relationship("Property", back_populates="portfolio")


class Property(Base, TimestampMixin):
    __tablename__ = "properties"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50))  # Internal property code
    address = Column(String(500))
    city = Column(String(100))
    state = Column(String(50))
    zip_code = Column(String(20))
    property_type = Column(String(50))  # multifamily, retail, office, etc.
    
    # Relationships
    organization = relationship("Organization")
    portfolio = relationship("Portfolio", back_populates="properties")
    contracts = relationship("Contract", back_populates="property")
    invoices = relationship("Invoice", back_populates="property")


class Vendor(Base, TimestampMixin):
    __tablename__ = "vendors"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    name = Column(String(255), nullable=False)
    legal_name = Column(String(255))
    vendor_code = Column(String(50))
    email = Column(String(255))
    phone = Column(String(50))
    address = Column(String(500))
    tax_id = Column(String(50))
    service_categories = Column(JSON, default=[])  # ["landscaping", "hvac", "plumbing"]
    
    # Relationships
    organization = relationship("Organization", back_populates="vendors")
    contracts = relationship("Contract", back_populates="vendor")
    invoices = relationship("Invoice", back_populates="vendor")
    
    __table_args__ = (
        Index('idx_vendor_org_name', 'organization_id', 'name'),
    )


# ============================================================================
# CONTRACTS
# ============================================================================

class Contract(Base, TimestampMixin):
    __tablename__ = "contracts"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=True)  # Null = portfolio-wide
    
    # Metadata
    contract_number = Column(String(100))
    title = Column(String(255))
    service_category = Column(String(100))  # landscaping, hvac, etc.
    status = Column(Enum(ContractStatus), default=ContractStatus.DRAFT)
    
    # Dates
    effective_date = Column(Date)
    expiration_date = Column(Date)
    renewal_date = Column(Date)
    auto_renewal = Column(Boolean, default=False)
    
    # File storage
    file_path = Column(String(500))  # S3 path or local path
    file_name = Column(String(255))
    extracted_text = Column(Text)  # Full OCR text
    
    # Escalation terms
    escalation_type = Column(String(50))  # fixed_percent, cpi_cap, amendment_required
    escalation_percent = Column(Numeric(5, 2))  # Annual % increase allowed
    escalation_notes = Column(Text)
    
    # Relationships
    organization = relationship("Organization")
    vendor = relationship("Vendor", back_populates="contracts")
    property = relationship("Property", back_populates="contracts")
    clauses = relationship("ContractClause", back_populates="contract", cascade="all, delete-orphan")
    rate_tables = relationship("ContractRateTable", back_populates="contract", cascade="all, delete-orphan")
    amendments = relationship("ContractAmendment", back_populates="contract")
    
    __table_args__ = (
        Index('idx_contract_org_vendor', 'organization_id', 'vendor_id'),
        Index('idx_contract_dates', 'effective_date', 'expiration_date'),
    )


class ContractClause(Base, TimestampMixin):
    __tablename__ = "contract_clauses"
    
    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    
    # Clause identification
    clause_id = Column(String(50))  # e.g., "3.2.1"
    section_reference = Column(String(100))  # e.g., "Section 3.2.1 - Pricing"
    clause_type = Column(String(100))  # pricing, frequency, emergency, sla, etc.
    
    # Content
    text_content = Column(Text)
    start_char = Column(Integer)  # Position in document
    end_char = Column(Integer)
    
    # Parsed data
    parsed_data = Column(JSON)  # Structured extraction
    
    # Relationships
    contract = relationship("Contract", back_populates="clauses")


class ContractRateTable(Base, TimestampMixin):
    __tablename__ = "contract_rate_tables"
    
    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    
    # Service details
    service_description = Column(String(255))
    service_code = Column(String(50))
    unit = Column(String(50))  # hour, sqft, visit, month, etc.
    unit_rate = Column(Numeric(10, 2))
    
    # Tiered/seasonal
    tier_min = Column(Numeric(10, 2))  # Minimum for this tier
    tier_max = Column(Numeric(10, 2))  # Maximum for this tier
    season = Column(String(50))  # spring, summer, fall, winter
    
    # Time-based
    effective_from = Column(Date)
    effective_to = Column(Date)
    
    # Emergency rates
    is_emergency_rate = Column(Boolean, default=False)
    is_after_hours_rate = Column(Boolean, default=False)
    
    # Relationships
    contract = relationship("Contract", back_populates="rate_tables")


class ContractAmendment(Base, TimestampMixin):
    __tablename__ = "contract_amendments"
    
    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    amendment_number = Column(String(50))
    effective_date = Column(Date)
    description = Column(Text)
    file_path = Column(String(500))
    
    # Relationships
    contract = relationship("Contract", back_populates="amendments")


# ============================================================================
# INVOICES
# ============================================================================

class Invoice(Base, TimestampMixin):
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=True)
    
    # Invoice details
    invoice_number = Column(String(100), nullable=False)
    invoice_date = Column(Date, nullable=False)
    service_period_start = Column(Date)
    service_period_end = Column(Date)
    due_date = Column(Date)
    
    # Amounts
    subtotal = Column(Numeric(12, 2))
    tax = Column(Numeric(12, 2))
    total = Column(Numeric(12, 2), nullable=False)
    
    # File storage
    file_path = Column(String(500))
    file_name = Column(String(255))
    extracted_text = Column(Text)
    extraction_data = Column(JSON)  # Raw OCR extraction
    
    # Processing
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime(timezone=True))
    
    # Deduplication
    duplicate_of_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    is_duplicate = Column(Boolean, default=False)
    
    # Relationships
    organization = relationship("Organization")
    vendor = relationship("Vendor", back_populates="invoices")
    property = relationship("Property", back_populates="invoices")
    line_items = relationship("InvoiceLineItem", back_populates="invoice", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="invoice")
    duplicate_of = relationship("Invoice", remote_side=[id])
    
    __table_args__ = (
        Index('idx_invoice_org_vendor', 'organization_id', 'vendor_id'),
        Index('idx_invoice_number', 'invoice_number'),
        Index('idx_invoice_date', 'invoice_date'),
    )


class InvoiceLineItem(Base, TimestampMixin):
    __tablename__ = "invoice_line_items"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Line details
    line_number = Column(Integer)
    description = Column(Text)
    service_code = Column(String(50))
    po_number = Column(String(100))
    wo_number = Column(String(100))
    
    # Quantities
    quantity = Column(Numeric(12, 4))
    unit = Column(String(50))
    unit_rate = Column(Numeric(12, 4))
    line_amount = Column(Numeric(12, 2), nullable=False)
    
    # Classification
    is_emergency = Column(Boolean)
    is_after_hours = Column(Boolean)
    
    # Location in invoice
    page_number = Column(Integer)
    bounding_box = Column(JSON)  # {x, y, width, height} for highlighting
    
    # Relationships
    invoice = relationship("Invoice", back_populates="line_items")
    findings = relationship("Finding", secondary="finding_invoice_lines")


# ============================================================================
# FINDINGS & AUDIT
# ============================================================================

class Finding(Base, TimestampMixin):
    __tablename__ = "findings"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=True)
    
    # Finding classification
    finding_type = Column(Enum(FindingType), nullable=False)
    severity = Column(Enum(FindingSeverity), nullable=False)
    status = Column(Enum(FindingStatus), default=FindingStatus.NEW)
    confidence_score = Column(Integer)  # 0-100
    
    # Financial impact
    amount = Column(Numeric(12, 2), nullable=False)  # Overbilled amount
    recurring = Column(Boolean, default=False)
    annualized_amount = Column(Numeric(12, 2))  # For recurring items
    
    # Details
    title = Column(String(255))
    description = Column(Text)
    calculation_details = Column(JSON)  # Inputs, formula, outputs
    recommended_action = Column(Text)
    
    # Validation
    needs_evidence = Column(Boolean, default=False)
    evidence_description = Column(Text)
    
    # Approval tracking
    verified_savings = Column(Boolean, default=False)
    verified_at = Column(DateTime(timezone=True))
    verified_by_id = Column(Integer, ForeignKey("users.id"))
    rejection_reason = Column(Text)
    
    # Relationships
    organization = relationship("Organization")
    invoice = relationship("Invoice", back_populates="findings")
    contract = relationship("Contract")
    vendor = relationship("Vendor")
    property = relationship("Property")
    verified_by = relationship("User", foreign_keys=[verified_by_id])
    evidence_items = relationship("FindingEvidence", back_populates="finding", cascade="all, delete-orphan")
    approvals = relationship("Approval", back_populates="finding")
    
    __table_args__ = (
        Index('idx_finding_org_status', 'organization_id', 'status'),
        Index('idx_finding_type', 'finding_type'),
    )


# Association table for findings to invoice line items (many-to-many)
finding_invoice_lines = Column.__table_copy__(
    'finding_invoice_lines',
    Base.metadata,
    Column('finding_id', Integer, ForeignKey('findings.id'), primary_key=True),
    Column('line_item_id', Integer, ForeignKey('invoice_line_items.id'), primary_key=True),
)


class FindingEvidence(Base, TimestampMixin):
    __tablename__ = "finding_evidence"
    
    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id"), nullable=False)
    
    # Evidence type
    evidence_type = Column(String(50))  # contract_clause, invoice_snippet, calculation, attachment
    
    # References
    contract_clause_id = Column(Integer, ForeignKey("contract_clauses.id"))
    invoice_line_item_id = Column(Integer, ForeignKey("invoice_line_items.id"))
    
    # Content
    title = Column(String(255))
    content = Column(Text)
    file_path = Column(String(500))
    metadata = Column(JSON)
    
    # Relationships
    finding = relationship("Finding", back_populates="evidence_items")
    contract_clause = relationship("ContractClause")
    invoice_line_item = relationship("InvoiceLineItem")


class Approval(Base, TimestampMixin):
    __tablename__ = "approvals"
    
    id = Column(Integer, primary_key=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    action = Column(String(50))  # approved, rejected, disputed
    comment = Column(Text)
    
    # Relationships
    finding = relationship("Finding", back_populates="approvals")
    user = relationship("User", back_populates="approvals")


# ============================================================================
# BILLING
# ============================================================================

class BillingPlan(Base, TimestampMixin):
    __tablename__ = "billing_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, unique=True)
    
    base_fee = Column(Numeric(10, 2), default=0)
    savings_share_percent = Column(Numeric(5, 2), default=20.0)  # % of verified savings
    
    # Relationships
    organization = relationship("Organization", back_populates="billing_plan")
    invoices = relationship("BillingInvoice", back_populates="billing_plan")


class BillingInvoice(Base, TimestampMixin):
    __tablename__ = "billing_invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    billing_plan_id = Column(Integer, ForeignKey("billing_plans.id"), nullable=False)
    
    # Period
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date)
    
    # Amounts
    base_fee = Column(Numeric(10, 2))
    verified_annual_savings = Column(Numeric(12, 2))
    savings_fee = Column(Numeric(12, 2))
    total = Column(Numeric(12, 2), nullable=False)
    
    # Status
    paid = Column(Boolean, default=False)
    paid_at = Column(DateTime(timezone=True))
    
    # Relationships
    organization = relationship("Organization")
    billing_plan = relationship("BillingPlan", back_populates="invoices")


# ============================================================================
# JOBS & AUDIT LOGS
# ============================================================================

class Job(Base, TimestampMixin):
    __tablename__ = "jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    
    job_type = Column(String(50))  # ocr_contract, ocr_invoice, run_audit
    status = Column(Enum(JobStatus), default=JobStatus.PENDING)
    
    # References
    reference_type = Column(String(50))  # contract, invoice
    reference_id = Column(Integer)
    
    # Progress
    progress = Column(Integer, default=0)  # 0-100
    result = Column(JSON)
    error = Column(Text)
    
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    organization = relationship("Organization")


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    action = Column(String(100), nullable=False)  # login, upload_invoice, approve_finding, etc.
    resource_type = Column(String(50))  # user, invoice, finding, etc.
    resource_id = Column(Integer)
    details = Column(JSON)
    ip_address = Column(String(50))
    
    # Relationships
    organization = relationship("Organization", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")
    
    __table_args__ = (
        Index('idx_audit_log_org_action', 'organization_id', 'action'),
        Index('idx_audit_log_created', 'created_at'),
    )
