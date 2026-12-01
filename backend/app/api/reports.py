"""PDF clinical report generation and download API route."""

from fastapi import APIRouter, Depends, Response

from app.security import AuthenticatedUser, get_current_user, record_audit_event
from app.services.analysis_service import AnalysisService
from app.services.report_service import generate_analysis_pdf
from app.services.storage_service import StorageService

router = APIRouter(prefix="/reports", tags=["Reports"])
analysis_service = AnalysisService()
storage_service = StorageService()


@router.get("/{analysis_id}")
async def get_analysis_report_pdf(
    analysis_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    result = analysis_service.get_analysis_result(user, analysis_id)
    pdf_bytes = generate_analysis_pdf(result, storage_service)
    record_audit_event(user.uid, "REPORT_GENERATED", "report", analysis_id)
    filename = f"demirjian_report_{result.get('patientReferenceId', analysis_id)}.pdf".replace(" ", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
