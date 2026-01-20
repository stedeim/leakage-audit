from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from datetime import datetime

from app.database import get_db
from app.models import Invoice, InvoiceLineItem, Job, JobStatus, Vendor, Property
from app.schemas import Invoice as InvoiceSchema, InvoiceCreate, UploadResponse, JobStatus as JobStatusSchema
from app.api.auth import get_current_active_user
from app.models import User
from app.services.document_processor import document_processor
from app.audit_engine.engine import AuditEngine
from app.config import settings

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_invoice(
    file: UploadFile = File(...),
    vendor_id: int = Form(...),
    property_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Upload an invoice file for processing.
    Supports PDF, CSV, images.
    """
    
    # Verify vendor belongs to user's organization
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id,
        Vendor.organization_id == current_user.organization_id
    ).first()
    
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found"
        )
    
    # Verify property if provided
    if property_id:
        property = db.query(Property).filter(
            Property.id == property_id,
            Property.organization_id == current_user.organization_id
        ).first()
        if not property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found"
            )
    
    # Save file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create job for processing
    job = Job(
        organization_id=current_user.organization_id,
        job_type="ocr_invoice",
        status=JobStatus.PENDING,
        reference_type="invoice",
        reference_id=None  # Will be set after invoice creation
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Process invoice (in real app, this would be async/background task)
    try:
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.utcnow()
        db.commit()
        
        # Extract data
        extracted_data = document_processor.process_invoice(file_path)
        
        # Create invoice record
        invoice = Invoice(
            organization_id=current_user.organization_id,
            vendor_id=vendor_id,
            property_id=property_id,
            invoice_number=extracted_data.get('invoice_number', f'AUTO_{timestamp}'),
            invoice_date=extracted_data.get('invoice_date', datetime.now().date()),
            total=extracted_data.get('total', 0),
            subtotal=extracted_data.get('subtotal'),
            tax=extracted_data.get('tax'),
            service_period_start=extracted_data.get('service_period_start'),
            service_period_end=extracted_data.get('service_period_end'),
            file_path=file_path,
            file_name=file.filename,
            extracted_text=extracted_data.get('raw_text', ''),
            extraction_data=extracted_data,
            processed=False
        )
        
        db.add(invoice)
        db.flush()
        
        # Create line items
        for line_data in extracted_data.get('line_items', []):
            line_item = InvoiceLineItem(
                invoice_id=invoice.id,
                line_number=line_data.get('line_number'),
                description=line_data.get('description'),
                service_code=line_data.get('service_code'),
                quantity=line_data.get('quantity'),
                unit=line_data.get('unit'),
                unit_rate=line_data.get('unit_rate'),
                line_amount=line_data.get('line_amount', 0)
            )
            db.add(line_item)
        
        # Mark invoice as processed
        invoice.processed = True
        invoice.processed_at = datetime.utcnow()
        
        # Update job
        job.reference_id = invoice.id
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.utcnow()
        job.progress = 100
        job.result = {"invoice_id": invoice.id}
        
        db.commit()
        db.refresh(invoice)
        
        # Run audit engine
        audit_engine = AuditEngine(db)
        findings = audit_engine.run_all_audits(invoice.id)
        
        return UploadResponse(
            id=invoice.id,
            filename=file.filename,
            file_path=file_path,
            job_id=job.id,
            message=f"Invoice processed successfully. {len(findings)} findings detected."
        )
        
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error = str(e)
        job.completed_at = datetime.utcnow()
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing invoice: {str(e)}"
        )


@router.get("", response_model=List[InvoiceSchema])
def list_invoices(
    skip: int = 0,
    limit: int = 100,
    vendor_id: Optional[int] = None,
    property_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List invoices with optional filters"""
    
    query = db.query(Invoice).filter(
        Invoice.organization_id == current_user.organization_id
    )
    
    if vendor_id:
        query = query.filter(Invoice.vendor_id == vendor_id)
    
    if property_id:
        query = query.filter(Invoice.property_id == property_id)
    
    invoices = query.order_by(Invoice.invoice_date.desc()).offset(skip).limit(limit).all()
    
    return invoices


@router.get("/{invoice_id}", response_model=InvoiceSchema)
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get invoice details"""
    
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.organization_id == current_user.organization_id
    ).first()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    return invoice


@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete an invoice"""
    
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.organization_id == current_user.organization_id
    ).first()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Delete file
    if invoice.file_path and os.path.exists(invoice.file_path):
        os.remove(invoice.file_path)
    
    db.delete(invoice)
    db.commit()
    
    return {"message": "Invoice deleted successfully"}


@router.post("/{invoice_id}/reprocess")
def reprocess_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Reprocess an invoice through the audit engine"""
    
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.organization_id == current_user.organization_id
    ).first()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Delete existing findings
    from app.models import Finding
    db.query(Finding).filter(Finding.invoice_id == invoice_id).delete()
    db.commit()
    
    # Run audit engine
    audit_engine = AuditEngine(db)
    findings = audit_engine.run_all_audits(invoice.id)
    
    return {
        "message": f"Invoice reprocessed. {len(findings)} findings detected.",
        "findings_count": len(findings)
    }
