from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import Optional
from middleware.auth_middleware import require_student, require_professor
import notifications.service as svc

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class CreateNotification(BaseModel):
    recipient_type: str
    recipient_id:   int
    title:          str
    message:        str
    type:           Optional[str] = "info"


class BroadcastPayload(BaseModel):
    class_name: str
    title:      str
    message:    str
    type:       Optional[str] = "info"


@router.get("/{recipient_type}/{recipient_id}")
def get_notifications(
    recipient_type: str,
    recipient_id:   int,
    unread_only: bool = Query(False),
    _=Depends(require_student),
):
    return {"notifications": svc.get_notifications(recipient_type, recipient_id, unread_only)}


@router.get("/{recipient_type}/{recipient_id}/unread-count")
def unread_count(recipient_type: str, recipient_id: int, _=Depends(require_student)):
    return {"count": svc.get_unread_count(recipient_type, recipient_id)}


@router.post("", status_code=201)
def create_notification(data: CreateNotification, _=Depends(require_professor)):
    notif = svc.create(
        data.recipient_type, data.recipient_id,
        data.title, data.message, data.type,
    )
    return {"message": "Notification created", "notification": notif}


@router.post("/broadcast", status_code=201)
def broadcast(data: BroadcastPayload, _=Depends(require_professor)):
    count = svc.broadcast_to_class(data.class_name, data.title, data.message, data.type)
    return {"message": f"Sent to {count} students"}


@router.put("/{notification_id}/read")
def mark_read(notification_id: int, _=Depends(require_student)):
    if not svc.mark_read(notification_id):
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Marked as read"}


@router.put("/{recipient_type}/{recipient_id}/read-all")
def mark_all_read(recipient_type: str, recipient_id: int, _=Depends(require_student)):
    updated = svc.mark_all_read(recipient_type, recipient_id)
    return {"message": f"{updated} notifications marked as read"}


@router.delete("/{notification_id}")
def delete_notification(notification_id: int, _=Depends(require_student)):
    if not svc.delete(notification_id):
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Deleted"}
