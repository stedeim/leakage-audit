from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from decimal import Decimal
from app.models import UserRole, FindingType, FindingStatus, FindingSeverity, ContractStatus


# ============================================================================
# BASE SCHEMAS
# ============================================================================

class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# AUTHENTICATION
# ============================================================================

class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ============================================================================
# ORGANIZATION
# ============================================================================

class OrganizationBase(BaseModel):
    name: str
    slug: str


class OrganizationCreate(OrganizationBase):
    pass


class Organization(OrganizationBase, TimestampSchema):
    id: int
    active: bool


# ============================================================================
# USER
# ============================================================================

class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRole


class UserCreate(UserBase):
    password: str
    organization_id: int


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    active: Optional[bool] = None


class User(UserBase, TimestampSchema):
    id: int
    organization_id: int
    active: bool


# ============================================================================
# PORTFOLIO
# ============================================================================

class PortfolioBase(BaseModel):
    name: str
    description: Optional[str] = None


class PortfolioCreate(PortfolioBase):
    organization_id: int


class Portfolio(PortfolioBase, TimestampSchema):
    id: int
    organization_id: int


# ============================================================================
# PROPERTY
# ============================================================================

class PropertyBase(BaseModel):
    name: str
    code: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    property_type: Optional[str] = None


class PropertyCreate(PropertyBase):
    portfolio_id: int


class Property(PropertyBase, TimestampSchema):
    id: int
    organization_id: int
    portfolio_id: int


# ============================================================================
# VENDOR
# ============================================================================

class VendorBase(BaseModel):
    name: str
    legal_name: Optional[str] = None
    vendor_code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    service_categories: List[str] = []


class VendorCreate(VendorBase):
    organization_id: int


class Vendor(VendorBase, TimestampSchema):
    id: int
    organization_id: int


# ============================================================================
# CONTRACT
# ============================================================================

class ContractClauseBase(BaseModel):
    clause_id: Optional[str] = None
    section_reference: Optional[str] = None
    clause_type: Optional[str] = None
    text_content: Optional[str] = None
    parsed_data: Optional[Dict[str, Any]] = None


class ContractClauseCreate(ContractClauseBase):
    pass


class ContractClause(ContractClauseBase, TimestampSchema):
    id: int
    contract_id: int


class ContractRateTableBase(BaseModel):
    service_description: str
    service_code: Optional[str] = None
    unit: str
    unit_rate: Decimal
    tier_min: Optional[Decimal] = None
    tier_max: Optional[Decimal] = None
    season: Optional[str] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    is_emergency_rate: bool = False
    is_after_hours_rate: bool = False


class ContractRateTableCreate(ContractRateTableBase):
    pass


class ContractRateTable(ContractRateTableBase, TimestampSchema):
    id: int
    contract_id: int


class ContractBase(BaseModel):
    vendor_id: int
    property_id: Optional[int] = None
    contract_number: Optional[str] = None
    title: Optional[str] = None
    service_category: Optional[str] = None
    effective_date: Optional[date] = None
    expiration_date: Optional[date] = None
    renewal_date: Optional[date] = None
    auto_renewal: bool = False
    escalation_type: Optional[str] = None
    escalation_percent: Optional[Decimal] = None
    escalation_notes: Optional[str] = None


class ContractCreate(ContractBase):
    organization_id: int


class Contract(ContractBase, TimestampSchema):
    id: int
    organization_id: int
    status: ContractStatus
    file_name: Optional[str] = None
    clauses: List[ContractClause] = []
    rate_tables: List[ContractRateTable] = []


# ============================================================================
# INVOICE
# ============================================================================

class InvoiceLineItemBase(BaseModel):
    line_number: Optional[int] = None
    description: Optional[str] = None
    service_code: Optional[str] = None
    po_number: Optional[str] = None
    wo_number: Optional[str] = None
    quantity: Optional[Decimal] = None
    unit: Optional[str] = None
    unit_rate: Optional[Decimal] = None
    line_amount: Decimal
    is_emergency: Optional[bool] = None
    is_after_hours: Optional[bool] = None


class InvoiceLineItemCreate(InvoiceLineItemBase):
    pass


class InvoiceLineItem(InvoiceLineItemBase, TimestampSchema):
    id: int
    invoice_id: int


class InvoiceBase(BaseModel):
    vendor_id: int
    property_id: Optional[int] = None
    invoice_number: str
    invoice_date: date
    service_period_start: Optional[date] = None
    service_period_end: Optional[date] = None
    due_date: Optional[date] = None
    subtotal: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    total: Decimal


class InvoiceCreate(InvoiceBase):
    organization_id: int
    line_items: List[InvoiceLineItemCreate] = []


class Invoice(InvoiceBase, TimestampSchema):
    id: int
    organization_id: int
    processed: bool
    is_duplicate: bool
    file_name: Optional[str] = None
    line_items: List[InvoiceLineItem] = []


# ============================================================================
# FINDINGS
# ============================================================================

class FindingEvidenceBase(BaseModel):
    evidence_type: str
    title: Optional[str] = None
    content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class FindingEvidence(FindingEvidenceBase, TimestampSchema):
    id: int
    finding_id: int


class FindingBase(BaseModel):
    finding_type: FindingType
    severity: FindingSeverity
    title: str
    description: Optional[str] = None
    amount: Decimal
    recurring: bool = False
    annualized_amount: Optional[Decimal] = None
    confidence_score: Optional[int] = None
    calculation_details: Optional[Dict[str, Any]] = None
    recommended_action: Optional[str] = None


class FindingCreate(FindingBase):
    invoice_id: int
    contract_id: Optional[int] = None
    vendor_id: int
    property_id: Optional[int] = None
    organization_id: int


class Finding(FindingBase, TimestampSchema):
    id: int
    organization_id: int
    invoice_id: int
    contract_id: Optional[int]
    vendor_id: int
    property_id: Optional[int]
    status: FindingStatus
    verified_savings: bool
    evidence_items: List[FindingEvidence] = []


class FindingApproval(BaseModel):
    action: str  # approved, rejected, disputed
    comment: Optional[str] = None


# ============================================================================
# DASHBOARD
# ============================================================================

class DashboardKPIs(BaseModel):
    verified_annual_savings: Decimal
    verified_monthly_savings: Decimal
    findings_awaiting_approval: int
    vendors_out_of_compliance: int
    total_invoices_processed: int
    total_findings: int


class VendorImpact(BaseModel):
    vendor_id: int
    vendor_name: str
    annual_impact: Decimal
    finding_count: int
    properties_affected: int


class DashboardData(BaseModel):
    kpis: DashboardKPIs
    top_vendors: List[VendorImpact]
    recent_findings: List[Finding]


# ============================================================================
# DISPUTE PACKET
# ============================================================================

class DisputePacketRequest(BaseModel):
    finding_ids: List[int]
    include_all_vendor_findings: bool = False


class DisputePacket(BaseModel):
    filename: str
    download_url: str


# ============================================================================
# UPLOADS
# ============================================================================

class UploadResponse(BaseModel):
    id: int
    filename: str
    file_path: str
    job_id: Optional[int] = None
    message: str


class JobStatus(BaseModel):
    job_id: int
    job_type: str
    status: str
    progress: int
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
