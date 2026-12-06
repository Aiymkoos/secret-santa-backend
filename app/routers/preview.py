from fastapi import APIRouter, HTTPException

from .. import link_preview
from ..auth import CurrentUser, rate_limit
from ..schemas import LinkPreviewIn

router = APIRouter(prefix="/api", tags=["link-preview"])


@router.post("/link-preview")
def preview(data: LinkPreviewIn, user: CurrentUser):
    rate_limit(f"preview:{user.id}", limit=30, period=3600)
    try:
        return link_preview.preview(data.url.strip())
    except link_preview.PreviewError:
        raise HTTPException(422, "preview_failed")
