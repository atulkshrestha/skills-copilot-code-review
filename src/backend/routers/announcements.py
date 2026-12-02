"""
Announcements endpoints for the High School Management System API
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_announcements() -> List[Dict[str, Any]]:
    """Get all active announcements (not expired and within date range)"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    announcements = []
    for ann in announcements_collection.find():
        ann["_id"] = str(ann.get("_id", ""))
        
        # Check expiration date (required)
        if not ann.get("expiration_date"):
            continue
        if ann["expiration_date"] < today:
            continue
        
        # Check start date (optional) - only show if today is on or after start_date
        start_date = ann.get("start_date")
        if start_date and start_date.strip() and start_date > today:
            continue
        
        announcements.append(ann)
    
    return announcements


@router.post("", response_model=Dict[str, Any])
def create_announcement(
    message: str,
    expiration_date: str,
    start_date: Optional[str] = None,
    username: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a new announcement
    
    - message: The announcement message text
    - expiration_date: Date when the announcement expires (YYYY-MM-DD format, required)
    - start_date: Date when the announcement becomes visible (YYYY-MM-DD format, optional)
    - username: Username of the teacher creating the announcement (required for auth)
    """
    
    # Verify user is a teacher
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid user")
    
    # Validate dates
    today = datetime.now().strftime("%Y-%m-%d")
    if expiration_date < today:
        raise HTTPException(status_code=400, detail="Expiration date must be in the future")
    
    if start_date and start_date < today:
        raise HTTPException(status_code=400, detail="Start date must be today or in the future")
    
    # Create announcement
    announcement = {
        "message": message,
        "expiration_date": expiration_date,
        "start_date": start_date,
        "created_at": today,
        "created_by": username
    }
    
    result = announcements_collection.insert_one(announcement)
    
    return {
        "id": str(result.inserted_id),
        "message": message,
        "expiration_date": expiration_date,
        "start_date": start_date,
        "created_at": today,
        "created_by": username
    }


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    message: Optional[str] = None,
    expiration_date: Optional[str] = None,
    start_date: Optional[str] = None,
    username: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update an announcement
    
    - announcement_id: ID of the announcement to update
    - message: Updated message (optional)
    - expiration_date: Updated expiration date (optional)
    - start_date: Updated start date (optional)
    - username: Username of the teacher (required for auth)
    """
    
    # Verify user is a teacher
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid user")
    
    # Find announcement
    try:
        ann_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    announcement = announcements_collection.find_one({"_id": ann_id})
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    # Validate dates if provided
    today = datetime.now().strftime("%Y-%m-%d")
    if expiration_date and expiration_date < today:
        raise HTTPException(status_code=400, detail="Expiration date must be in the future")
    
    if start_date and start_date < today:
        raise HTTPException(status_code=400, detail="Start date must be today or in the future")
    
    # Update announcement
    update_data = {}
    if message is not None:
        update_data["message"] = message
    if expiration_date is not None:
        update_data["expiration_date"] = expiration_date
    if start_date is not None:
        update_data["start_date"] = start_date
    
    if update_data:
        announcements_collection.update_one({"_id": ann_id}, {"$set": update_data})
    
    # Fetch updated announcement
    updated = announcements_collection.find_one({"_id": ann_id})
    updated["_id"] = str(updated["_id"])
    
    return updated


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    username: Optional[str] = None
) -> Dict[str, str]:
    """
    Delete an announcement
    
    - announcement_id: ID of the announcement to delete
    - username: Username of the teacher (required for auth)
    """
    
    # Verify user is a teacher
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid user")
    
    # Find and delete announcement
    try:
        ann_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    result = announcements_collection.delete_one({"_id": ann_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    return {"message": "Announcement deleted successfully"}
