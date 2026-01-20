"""
MedHelp Celery Tasks for Reports
Background processing tasks for report processing.
"""

import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(
    name='reports.process_report',
    bind=True,
    max_retries=3,
    default_retry_delay=60
)
def process_report_task(self, report_id: int) -> None:
    """
    Celery task to process an uploaded report.
    
    Handles:
    - Text extraction
    - Chunking
    - Embedding generation
    
    Retries up to 3 times on failure.
    """
    from .models import XRayReport
    from .services import ReportProcessingService
    
    logger.info(f"Starting report processing task for report {report_id}")
    
    try:
        report = XRayReport.objects.get(id=report_id)
    except XRayReport.DoesNotExist:
        logger.warning(f"Report {report_id} not found, skipping")
        return
    
    try:
        service = ReportProcessingService()
        service.process_report(report)
        logger.info(f"Report {report_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Report processing failed for {report_id}: {e}")
        
        # Update status on final failure
        if self.request.retries >= self.max_retries:
            report.ai_status = XRayReport.Status.FAILED
            report.processing_error = f"Processing failed after {self.max_retries} attempts: {str(e)}"
            report.save(update_fields=['ai_status', 'processing_error', 'updated_at'])
        else:
            # Retry
            raise self.retry(exc=e)


@shared_task(name='reports.cleanup_failed_reports')
def cleanup_failed_reports() -> None:
    """
    Periodic task to cleanup old failed reports.
    
    Removes reports stuck in 'processing' status for more than 1 hour.
    """
    from datetime import timedelta
    from .models import XRayReport
    
    threshold = timezone.now() - timedelta(hours=1)
    
    stuck_reports = XRayReport.objects.filter(
        ai_status=XRayReport.Status.PROCESSING,
        updated_at__lt=threshold
    )
    
    count = stuck_reports.count()
    if count > 0:
        stuck_reports.update(
            ai_status=XRayReport.Status.FAILED,
            processing_error='Processing timed out',
            updated_at=timezone.now()
        )
        logger.info(f"Marked {count} stuck reports as failed")


@shared_task(name='reports.retry_failed_processing')
def retry_failed_processing() -> None:
    """
    Periodic task to retry processing of recently failed reports.
    
    Retries reports that failed within the last 30 minutes.
    """
    from datetime import timedelta
    from .models import XRayReport
    from .services import ReportProcessingService
    
    threshold = timezone.now() - timedelta(minutes=30)
    
    failed_reports = XRayReport.objects.filter(
        ai_status=XRayReport.Status.FAILED,
        updated_at__gte=threshold,
        processing_error__icontains='timeout'
    )[:5]  # Limit to 5 at a time
    
    service = ReportProcessingService()
    
    for report in failed_reports:
        try:
            logger.info(f"Retrying failed report {report.id}")
            service.process_report(report)
        except Exception as e:
            logger.error(f"Retry failed for report {report.id}: {e}")
