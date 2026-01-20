from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from decimal import Decimal
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Finding, FindingStatus, Invoice, Vendor, Property
from app.schemas import DashboardData, DashboardKPIs, VendorImpact
from app.api.auth import get_current_active_user
from app.models import User

router = APIRouter()


@router.get("", response_model=DashboardData)
def get_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get dashboard data with KPIs and top vendors"""
    
    # Get verified findings
    verified_findings = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.verified_savings == True
    ).all()
    
    # Calculate KPIs
    verified_annual = sum(
        Decimal(str(f.annualized_amount or f.amount)) 
        for f in verified_findings
    )
    verified_monthly = verified_annual / 12 if verified_annual else Decimal('0')
    
    findings_awaiting = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.status.in_([FindingStatus.NEW, FindingStatus.UNDER_REVIEW])
    ).count()
    
    vendors_with_findings = db.query(func.count(func.distinct(Finding.vendor_id))).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.verified_savings == True
    ).scalar() or 0
    
    total_invoices = db.query(Invoice).filter(
        Invoice.organization_id == current_user.organization_id
    ).count()
    
    total_findings = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id
    ).count()
    
    kpis = DashboardKPIs(
        verified_annual_savings=verified_annual,
        verified_monthly_savings=verified_monthly,
        findings_awaiting_approval=findings_awaiting,
        vendors_out_of_compliance=vendors_with_findings,
        total_invoices_processed=total_invoices,
        total_findings=total_findings
    )
    
    # Get top vendors by impact
    vendor_impacts = db.query(
        Vendor.id,
        Vendor.name,
        func.sum(Finding.annualized_amount).label('annual_impact'),
        func.count(Finding.id).label('finding_count'),
        func.count(func.distinct(Finding.property_id)).label('properties_affected')
    ).join(Finding).filter(
        Finding.organization_id == current_user.organization_id,
        Finding.verified_savings == True
    ).group_by(Vendor.id, Vendor.name).order_by(
        func.sum(Finding.annualized_amount).desc()
    ).limit(10).all()
    
    top_vendors = [
        VendorImpact(
            vendor_id=v.id,
            vendor_name=v.name,
            annual_impact=Decimal(str(v.annual_impact or 0)),
            finding_count=v.finding_count,
            properties_affected=v.properties_affected
        )
        for v in vendor_impacts
    ]
    
    # Get recent findings
    recent_findings = db.query(Finding).filter(
        Finding.organization_id == current_user.organization_id
    ).order_by(Finding.created_at.desc()).limit(10).all()
    
    return DashboardData(
        kpis=kpis,
        top_vendors=top_vendors,
        recent_findings=recent_findings
    )
