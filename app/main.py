import logging
import uuid
import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .pdf_generator import generate_proposal_pdf

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Proposal PDF Generator", version="1.0.0")

# in-memory PDF store: id -> { bytes, filename, expires_at }
PDF_STORE: Dict[str, dict] = {}
PDF_TTL = 300  # 5 minutes


class AssetsModel(BaseModel):
    logo_base64: Optional[str] = None
    logo_filename: Optional[str] = None


class GenerateRequest(BaseModel):
    proposal: Dict[str, Any] = Field(..., description="Nested proposal object")
    assets: AssetsModel = Field(default_factory=AssetsModel)


@app.post("/generate-proposal-pdf")
async def generate_pdf(req: GenerateRequest):
    try:
        assets_dict = req.assets.model_dump()
        pdf_bytes = generate_proposal_pdf(proposal=req.proposal, assets=assets_dict)

        pdf_id = str(uuid.uuid4())
        PDF_STORE[pdf_id] = {
            "bytes": pdf_bytes,
            "filename": "proposal.pdf",
            "expires_at": time.time() + PDF_TTL,
        }

        return {
            "url": f"/proposal/{pdf_id}",
            "filename": "proposal.pdf",
            "size_bytes": len(pdf_bytes),
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("PDF generation failed")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(exc)}")


@app.get("/proposal/{pdf_id}")
async def download_pdf(pdf_id: str):
    entry = PDF_STORE.get(pdf_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="PDF not found or expired")
    if time.time() > entry["expires_at"]:
        PDF_STORE.pop(pdf_id, None)
        raise HTTPException(status_code=404, detail="PDF has expired")

    return Response(
        content=entry["bytes"],
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{entry["filename"]}"'},
    )


@app.get("/health")
async def health():
    # clean expired entries
    now = time.time()
    expired = [k for k, v in PDF_STORE.items() if now > v["expires_at"]]
    for k in expired:
        PDF_STORE.pop(k, None)
    return {"status": "ok", "cached_pdfs": len(PDF_STORE)}
