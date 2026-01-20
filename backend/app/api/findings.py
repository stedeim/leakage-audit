from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from app.database import get_db
from app.models import (
    Finding, FindingStatus, Approval, User, 
    Invoice, Contract, Vendor, UserRole
)
from app.schemas import (
    Finding as FindingSchema, FindingApproval,
    DisputePacketRequest, DisputePacket
)
from app.api.auth import get_current_active_user
from app.services.report_generator import dispute_packet_generator
from app.utils.auth import has_permission

router = APIRouter()


@router.get("", response_model=List[FindingSchema])
def list_findings(
    skip: int = 0,
    limit: int = 100,
    status: Optional[FindingStatus] = None,
    vendor_id: Optional[int] = None,
    property_id: Optional[int] = None,
    finding_type: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List findings with filters"""
    
    query = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id
    )
    
    if status:
        query = query.filter(Finding.status == status)
    
    if vendor_id:
        query = query.filter(Finding.vendor_id == vendor_id)
    
    if property_id:
        query = query.filter(Finding.property_id == property_id)
    
    if finding_type:
        query = query.filter(Finding.finding_type == finding_type)
    
    findings = query.order_by(Finding.created_at.desc()).offset(skip).limit(limit).all()
    
    return findings


@router.get("/{finding_id}", response_model=FindingSchema)
def get_finding(
    finding_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get finding details"""
    
    finding = db.query(Finding).filter(
        Finding.id == finding_id,
        Finding.organization_id == current_user.organization_id
    ).first()
    
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )
    
    return finding


@router.post("/{finding_id}/approve")
def approve_finding(
    finding_id: int,
    approval_data: FindingApproval,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Approve or reject a finding"""
    
    # Check if user has approval permissions
    if not has_permission(current_user, UserRole.ASSET_MANAGER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to approve findings"
        )
    
    finding = db.query(Finding).filter(
        Finding.id == finding_id,
        Finding.organization_id == current_user.organization_id
    ).first()
    
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )
    
    # Create approval record
    approval = Approval(
        finding_id=finding_id,
        user_id=current_user.id,
        action=approval_data.action,
        comment=approval_data.comment
    )
    db.add(approval)
    
    # Update finding status based on action
    if approval_data.action == "approved":
        finding.status = FindingStatus.CLIENT_APPROVED
        finding.verified_savings = True
        finding.verified_at = datetime.utcnow()
        finding.verified_by_id = current_user.id
        
    elif approval_data.action == "rejected":
        finding.status = FindingStatus.CLIENT_REJECTED
        finding.verified_savings = False
        finding.rejection_reason = approval_data.comment
        
    elif approval_data.action == "disputed":
        finding.status = FindingStatus.DISPUTED
    
    db.commit()
    db.refresh(finding)
    
    return {
        "message": f"Finding {approval_data.action} successfully",
        "finding": finding
    }


@router.put("/{finding_id}/status")
def update_finding_status(
    finding_id: int,
    new_status: FindingStatus,
    comment: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update finding status"""
    
    finding = db.query(Finding).filter(
        Finding.id == finding_id,
        Finding.organization_id == current_user.organization_id
    ).first()
    
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )
    
    old_status = finding.status
    finding.status = new_status
    
    # Log the status change
    approval = Approval(
        finding_id=finding_id,
        user_id=current_user.id,
        action=f"status_change_{old_status}_to_{new_status}",
        comment=comment
    )
    db.add(approval)
    
    db.commit()
    db.refresh(finding)
    
    return finding


@router.post("/dispute-packet", response_model=DisputePacket)
def generate_dispute_packet(
    request: DisputePacketRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Generate a dispute packet PDF for selected findings"""
    
    # Get findings
    findings = db.query(Finding).filter(
        Finding.id.in_(request.finding_ids),
        Finding.organization_id == current_user.organization_id
    ).all()
    
    if not findings:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No findings found with the specified IDs"
        )
    
    # Get related data
    invoice_ids = list(set(f.invoice_id for f in findings))
    invoices = db.query(Invoice).filter(Invoice.id.in_(invoice_ids)).all()
    
    contract_ids = list(set(f.contract_id for f in findings if f.contract_id))
    contracts = db.query(Contract).filter(Contract.id.in_(contract_ids)).all() if contract_ids else []
    
    vendor_ids = list(set(f.vendor_id for f in findings))
    vendors = db.query(Vendor).filter(Vendor.id.in_(vendor_ids)).all()
    
    # Convert to dicts
    findings_dict = [_finding_to_dict(f) for f in findings]
    invoices_dict = [_invoice_to_dict(i) for i in invoices]
    contracts_dict = [_contract_to_dict(c) for c in contracts]
    vendors_dict = [_vendor_to_dict(v) for v in vendors]
    
    # Generate packet
    if len(vendors) == 1 or request.include_all_vendor_findings:
        # Single vendor packet
        filepath = dispute_packet_generator.generate_vendor_packet(
            vendors_dict[0], findings_dict, invoices_dict, contracts_dict
        )
    elif len(findings) == 1:
        # Single finding packet
        finding_dict = findings_dict[0]
        invoice_dict = next((i for i in invoices_dict if i['id'] == finding_dict['invoice_id']), {})
        contract_dict = next((c for c in contracts_dict if c['id'] == finding_dict.get('contract_id')), {})
        vendor_dict = next((v for v in vendors_dict if v['id'] == finding_dict['vendor_id']), {})
        
        filepath = dispute_packet_generator.generate_finding_packet(
            finding_dict, invoice_dict, contract_dict, vendor_dict
        )
    else:
        # Multi-vendor packet - use first vendor as primary
        filepath = dispute_packet_generator.generate_vendor_packet(
            vendors_dict[0], findings_dict, invoices_dict, contracts_dict
        )
    
    # Get filename
    filename = os.path.basename(filepath)
    download_url = f"/downloads/{filename}"
    
    return DisputePacket(
        filename=filename,
        download_url=download_url
    )


@router.get("/dispute-packet/{filename}")
def download_dispute_packet(filename: str):
    """Download a generated dispute packet"""
    filepath = os.path.join("/tmp/dispute-packets", filename)
    
    if not os.path.exists(filepath):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return FileResponse(
        filepath,
        media_type="application/pdf",
        filename=filename
    )


@router.get("/stats/summary")
def get_findings_summary(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get summary statistics for findings"""
    
    # Total findings
    total_findings = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id
    ).count()
    
    # Awaiting approval
    awaiting_approval = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.status.in_([FindingStatus.NEW, FindingStatus.UNDER_REVIEW])
    ).count()
    
    # Verified savings
    verified_findings = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.verified_savings == True
    ).all()
    
    # Calculate totals
    total_amount = sum(Decimal(str(f.amount)) for f in verified_findings)
    total_annualized = sum(
        Decimal(str(f.annualized_amount or f.amount)) 
        for f in verified_findings
    )
    
    # By type
    from sqlalchemy import func
    by_type = db.query(
        Finding.finding_type,
        func.count(Finding.id).label('count'),
        func.sum(Finding.amount).label('total_amount')
    ).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.verified_savings == True
    ).group_by(Finding.finding_type).all()
    
    type_breakdown = [
        {
            "finding_type": item.finding_type,
            "count": item.count,
            "total_amount": float(item.total_amount) if item.total_amount else 0
        }
        for item in by_type
    ]
    
    return {
        "total_findings": total_findings,
        "awaiting_approval": awaiting_approval,
        "verified_findings": len(verified_findings),
        "verified_one_time_savings": float(total_amount),
        "verified_annual_savings": float(total_annualized),
        "by_type": type_breakdown
    }


# Helper functions to convert ORM models to dicts
def _finding_to_dict(finding: Finding) -> dict:
    return {
        "id": finding.id,
        "finding_type": finding.finding_type,
        "severity": finding.severity,
        "title": finding.title,
        "description": finding.description,
        "amount": finding.amount,
        "recurring": finding.recurring,
        "annualized_amount": finding.annualized_amount,
        "confidence_score": finding.confidence_score,
        "calculation_details": finding.calculation_details,
        "recommended_action": finding.recommended_action,
        "invoice_id": finding.invoice_id,
        "contract_id": finding.contract_id,
        "vendor_id": finding.vendor_id,
        "evidence_items": [_evidence_to_dict(e) for e in finding.evidence_items]
    }


def _evidence_to_dict(evidence) -> dict:
    return {
        "id": evidence.id,
        "evidence_type": evidence.evidence_type,
        "title": evidence.title,
        "content": evidence.content,
        "metadata": evidence.metadata
    }


def _invoice_to_dict(invoice: Invoice) -> dict:
    return {
        "id": invoice.id,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "total": invoice.total,
        "service_period_start": invoice.service_period_start,
        "service_period_end": invoice.service_period_end
    }


def _contract_to_dict(contract: Contract) -> dict:
    return {
        "id": contract.id,
        "contract_number": contract.contract_number,
        "title": contract.title,
        "effective_date": contract.effective_date,
        "expiration_date": contract.expiration_date
    }


def _vendor_to_dict(vendor: Vendor) -> dict:
    return {
        "id": vendor.id,
        "name": vendor.name,
        "email": vendor.email,
        "phone": vendor.phone
    }


import os
