from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.models import User, Organization, BillingPlan, UserRole
from app.schemas import Token, UserCreate, User as UserSchema, Organization as OrgSchema
from app.utils.auth import (
    authenticate_user, create_access_token, get_password_hash,
    get_current_user
)
from app.config import settings

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")


def get_current_active_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """Dependency to get current active user from token"""
    user = get_current_user(db, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user and organization"""
    
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if organization exists
    org = db.query(Organization).filter(Organization.id == user_data.organization_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Create user
    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        role=user_data.role,
        organization_id=user_data.organization_id
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login and get access token"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=access_token_expires
    )
    
    # Update last login
    from datetime import datetime
    user.last_login = datetime.utcnow()
    db.commit()
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserSchema)
def get_me(current_user: User = Depends(get_current_active_user)):
    """Get current user info"""
    return current_user


@router.post("/setup", response_model=OrgSchema)
def setup_organization(
    org_name: str,
    org_slug: str,
    admin_email: str,
    admin_password: str,
    admin_name: str,
    db: Session = Depends(get_db)
):
    """
    Initial setup: Create organization, admin user, and billing plan.
    This endpoint should be protected in production (e.g., one-time use or admin-only).
    """
    
    # Check if organization slug already exists
    existing_org = db.query(Organization).filter(Organization.slug == org_slug).first()
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization slug already exists"
        )
    
    # Check if admin email already exists
    existing_user = db.query(User).filter(User.email == admin_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin email already registered"
        )
    
    # Create organization
    org = Organization(
        name=org_name,
        slug=org_slug,
        active=True
    )
    db.add(org)
    db.flush()
    
    # Create admin user
    hashed_password = get_password_hash(admin_password)
    admin = User(
        email=admin_email,
        hashed_password=hashed_password,
        full_name=admin_name,
        role=UserRole.ADMIN,
        organization_id=org.id,
        active=True
    )
    db.add(admin)
    
    # Create billing plan
    billing_plan = BillingPlan(
        organization_id=org.id,
        base_fee=0,
        savings_share_percent=settings.DEFAULT_SAVINGS_SHARE_PERCENT
    )
    db.add(billing_plan)
    
    db.commit()
    db.refresh(org)
    
    return org
