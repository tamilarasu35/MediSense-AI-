"""
doctors.py
MediSense AI — Doctor Management & Ratings Router
"""

from datetime import datetime, timezone
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from api.database import get_db
from api.db_models import Doctor, DoctorReview

router = APIRouter(tags=["Doctors"])

# ─── Pydantic Schemas ─────────────────────────────────────────────────────────

class DoctorCreateRequest(BaseModel):
    name: str = Field(..., description="Doctor's full name")
    avatar: Optional[str] = Field("avatar_default", description="Preset avatar code or image URI")
    specialty: str = Field(..., description="Medical Domain (e.g. Cardiology)")
    experience: int = Field(..., ge=0, description="Years of experience")
    qualification: str = Field(..., description="Academic credential (e.g. MD, MBBS)")
    affiliation: str = Field(..., description="Hospital affiliation")
    contact: Optional[str] = None

class DoctorReviewCreateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Star rating from 1 to 5")
    review: Optional[str] = Field(None, description="Review notes")

class ReviewResponse(BaseModel):
    review_id: str
    rating: int
    review: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class DoctorResponse(BaseModel):
    doctor_id: str
    name: str
    avatar: Optional[str]
    specialty: str
    experience: int
    qualification: str
    affiliation: str
    contact: Optional[str]
    average_rating: float
    total_reviews: int
    reviews: List[ReviewResponse]
    created_at: datetime

    class Config:
        from_attributes = True

# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/doctors", response_model=List[DoctorResponse])
def list_doctors(sort_by: Optional[str] = None, db: Session = Depends(get_db)):
    """
    List all doctors with reviews and computed average ratings.
    Sort by: highest_rating, most_experienced, specialty
    """
    query = db.query(Doctor)
    doctors = query.all()

    results = []
    for doc in doctors:
        # Calculate stats
        reviews_list = doc.reviews
        num_reviews = len(reviews_list)
        avg_rating = 0.0
        if num_reviews > 0:
            avg_rating = sum(r.rating for r in reviews_list) / num_reviews

        # Map reviews
        mapped_reviews = [
            ReviewResponse(
                review_id=r.review_id,
                rating=r.rating,
                review=r.review,
                created_at=r.created_at
            ) for r in reviews_list
        ]
        # Sort reviews by date desc
        mapped_reviews.sort(key=lambda r: r.created_at, reverse=True)

        results.append(
            DoctorResponse(
                doctor_id=doc.doctor_id,
                name=doc.name,
                avatar=doc.avatar,
                specialty=doc.specialty,
                experience=doc.experience,
                qualification=doc.qualification,
                affiliation=doc.affiliation,
                contact=doc.contact,
                average_rating=round(avg_rating, 2),
                total_reviews=num_reviews,
                reviews=mapped_reviews,
                created_at=doc.created_at
            )
        )

    # Sorting
    if sort_by == "highest_rating":
        results.sort(key=lambda d: d.average_rating, reverse=True)
    elif sort_by == "most_experienced":
        results.sort(key=lambda d: d.experience, reverse=True)
    elif sort_by == "specialty":
        results.sort(key=lambda d: d.specialty.lower())
    else:
        results.sort(key=lambda d: d.created_at, reverse=True)

    return results

@router.post("/doctors", response_model=DoctorResponse, status_code=status.HTTP_201_CREATED)
def create_doctor(req: DoctorCreateRequest, db: Session = Depends(get_db)):
    """Add a new doctor to the registry."""
    doc = Doctor(
        doctor_id=str(uuid.uuid4()),
        name=req.name,
        avatar=req.avatar,
        specialty=req.specialty,
        experience=req.experience,
        qualification=req.qualification,
        affiliation=req.affiliation,
        contact=req.contact,
        created_at=datetime.now(timezone.utc)
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    return DoctorResponse(
        doctor_id=doc.doctor_id,
        name=doc.name,
        avatar=doc.avatar,
        specialty=doc.specialty,
        experience=doc.experience,
        qualification=doc.qualification,
        affiliation=doc.affiliation,
        contact=doc.contact,
        average_rating=0.0,
        total_reviews=0,
        reviews=[],
        created_at=doc.created_at
    )

@router.post("/doctor/{doctor_id}/review", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def submit_doctor_review(doctor_id: str, req: DoctorReviewCreateRequest, db: Session = Depends(get_db)):
    """Submit rating and feedback for a doctor."""
    doc = db.query(Doctor).filter(Doctor.doctor_id == doctor_id).first()
    if not doc:
        raise HTTPException(
            status_code=404,
            detail=f"Doctor {doctor_id} not found"
        )
    
    rev = DoctorReview(
        review_id=str(uuid.uuid4()),
        doctor_id=doctor_id,
        rating=req.rating,
        review=req.review,
        created_at=datetime.now(timezone.utc)
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)

    return ReviewResponse(
        review_id=rev.review_id,
        rating=rev.rating,
        review=rev.review,
        created_at=rev.created_at
    )
