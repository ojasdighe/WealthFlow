from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.client import Client, InvestmentGoal
from app.models.user import User
from app.api.v1.auth import get_current_user
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse, GoalCreate, GoalResponse
from datetime import datetime

router = APIRouter()

@router.get("/", response_model=List[ClientResponse])
def get_clients(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all clients for the current advisor"""
    clients = db.query(Client).filter(
        Client.advisor_id == current_user.id
    ).offset(skip).limit(limit).all()
    return clients

@router.post("/", response_model=ClientResponse)
def create_client(
    client_data: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new client"""
    # Check if email already exists
    existing_client = db.query(Client).filter(Client.email == client_data.email).first()
    if existing_client:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    db_client = Client(
        **client_data.dict(),
        advisor_id=current_user.id
    )
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return db_client

@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific client"""
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    return client

@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    client_data: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a client"""
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    for field, value in client_data.dict(exclude_unset=True).items():
        setattr(client, field, value)
    
    db.commit()
    db.refresh(client)
    return client

@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a client"""
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    db.delete(client)
    db.commit()
    return {"message": "Client deleted successfully"}

@router.post("/{client_id}/goals", response_model=GoalResponse)
def create_goal(
    client_id: int,
    goal_data: GoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new investment goal for a client"""
    # Verify client belongs to current advisor
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    db_goal = InvestmentGoal(
        **goal_data.dict(),
        client_id=client_id
    )
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)
    return db_goal

@router.get("/{client_id}/goals", response_model=List[GoalResponse])
def get_client_goals(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all goals for a client"""
    # Verify client belongs to current advisor
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    goals = db.query(InvestmentGoal).filter(InvestmentGoal.client_id == client_id).all()
    return goals

@router.put("/{client_id}/risk-profile")
def update_risk_profile(
    client_id: int,
    risk_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update client risk profile"""
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    client.risk_profile = risk_data.get('risk_profile')
    client.risk_assessment_data = risk_data.get('assessment')
    
    db.commit()
    db.refresh(client)
    return client

@router.put("/{client_id}/kyc")
def update_kyc_status(
    client_id: int,
    kyc_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update client KYC status"""
    client = db.query(Client).filter(
        Client.id == client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    client.kyc_status = kyc_data.get('status')
    if kyc_data.get('documents'):
        client.kyc_documents = kyc_data.get('documents')
    
    db.commit()
    db.refresh(client)
    return client