"""
MedHelp Report Processing Services
Handles report parsing, chunking, and processing orchestration.
"""

import logging

from django.conf import settings
from django.db import transaction

from .cnn_client import CNNClient
from .models import XRayReport, ReportChunk

logger = logging.getLogger(__name__)


class ReportProcessingService:
    """
    Service for processing uploaded X-ray reports.
    
    Handles:
    - Text extraction (PDF/Image)
    - Text chunking
    - Embedding generation
    - Storage
    """
    
    def __init__(self):
        self._chunk_size = getattr(settings, 'CHUNK_SIZE', 1000)
        self._chunk_overlap = getattr(settings, 'CHUNK_OVERLAP', 200)
    
    def process_report_async(self, report_id: int) -> None:
        """
        Trigger async processing of a report.
        
        In development (CELERY_TASK_ALWAYS_EAGER=True), runs synchronously.
        In production, dispatches to Celery worker.
        """
        from .tasks import process_report_task
        process_report_task.delay(report_id)
    
    def process_report(self, report: XRayReport) -> None:
        """
        Process a report synchronously.
        
        Steps:
        1. Update status to processing
        2. Extract text from file
        3. Chunk text
        4. Generate and store embeddings
        5. Update status to completed
        """
        try:
            # Update status
            report.ai_status = XRayReport.Status.PROCESSING
            report.save(update_fields=['ai_status', 'updated_at'])
            
            logger.info(f"Processing report {report.id}")

            # Additive CNN sidecar analysis for image reports only.
            cnn_result = self._run_cnn_analysis(report)
            report.cnn_status = cnn_result['cnn_status']
            report.cnn_label = cnn_result['cnn_label']
            report.cnn_confidence = cnn_result['cnn_confidence']
            report.cnn_conclusion = cnn_result['cnn_conclusion']
            
            # Step 1: Extract text
            extracted_text, metadata = self._extract_text(report)
            
            if not extracted_text or len(extracted_text.strip()) < 20:
                error_msg = metadata.get('error', 'No text could be extracted from the report.')
                logger.warning(f"Report {report.id}: {error_msg}")
                report.ai_status = XRayReport.Status.FAILED
                report.processing_error = error_msg
                report.save(update_fields=[
                    'ai_status',
                    'processing_error',
                    'cnn_status',
                    'cnn_label',
                    'cnn_confidence',
                    'cnn_conclusion',
                    'updated_at',
                ])
                return
            
            # Store extracted text
            report.extracted_text = extracted_text
            report.metadata = metadata
            report.save(update_fields=['extracted_text', 'metadata', 'updated_at'])
            
            # Step 2: Chunk text
            chunks = self._chunk_text(extracted_text)
            logger.info(f"Report {report.id}: Created {len(chunks)} chunks")
            
            # Step 3: Create chunk records
            with transaction.atomic():
                # Delete existing chunks
                ReportChunk.objects.filter(report=report).delete()
                
                # Create new chunks
                chunk_objects = []
                for idx, chunk_text in enumerate(chunks):
                    chunk_obj = ReportChunk(
                        report=report,
                        chunk_index=idx,
                        chunk_text=chunk_text,
                        metadata={'source_id': report.id}
                    )
                    chunk_objects.append(chunk_obj)
                
                ReportChunk.objects.bulk_create(chunk_objects, batch_size=100)
            
            # Step 4: Generate embeddings
            self._generate_embeddings(report)
            
            # Step 5: Mark as completed
            report.ai_status = XRayReport.Status.COMPLETED
            report.processing_error = ''
            report.save(update_fields=[
                'ai_status',
                'processing_error',
                'cnn_status',
                'cnn_label',
                'cnn_confidence',
                'cnn_conclusion',
                'updated_at',
            ])
            
            logger.info(f"Report {report.id} processed successfully")
            
        except Exception as e:
            logger.exception(f"Failed to process report {report.id}: {e}")
            report.ai_status = XRayReport.Status.FAILED
            report.processing_error = str(e)
            report.save(update_fields=[
                'ai_status',
                'processing_error',
                'cnn_status',
                'cnn_label',
                'cnn_confidence',
                'cnn_conclusion',
                'updated_at',
            ])
    
    def _extract_text(self, report: XRayReport) -> tuple:
        """
        Extract text from report file.
        
        Returns:
            tuple: (extracted_text, metadata_dict)
        """
        from apps.rag_engine.parsers import get_parser
        
        file_path = report.file.path if report.file else None
        
        if not file_path:
            return '', {'error': 'No file path available'}
        
        # Determine parser based on file type
        if report.file_type == XRayReport.FileType.PDF:
            source_type = 'pdf'
        else:
            source_type = 'image'
        
        try:
            parser = get_parser(source_type)
            parsed = parser.parse(file_path=file_path)
            return parsed.text, parsed.metadata
        except Exception as e:
            logger.error(f"Text extraction failed for report {report.id}: {e}")
            return '', {'error': str(e)}
    
    def _chunk_text(self, text: str) -> list:
        """
        Split text into overlapping chunks.
        """
        from apps.rag_engine.chunking import recursive_split
        return recursive_split(
            text,
            chunk_size=self._chunk_size,
            chunk_overlap=self._chunk_overlap
        )
    
    def _generate_embeddings(self, report: XRayReport) -> None:
        """
        Generate and store embeddings for all chunks.
        """
        from apps.rag_engine.embeddings import EmbeddingService
        
        chunks = list(
            ReportChunk.objects.filter(report=report).order_by('chunk_index')
        )
        
        if not chunks:
            return
        
        emb_service = EmbeddingService()
        texts = [c.chunk_text for c in chunks]
        vectors = emb_service.embed(texts)
        
        # Update chunks with embeddings
        batch = []
        for chunk_obj, vec in zip(chunks, vectors):
            chunk_obj.embedding = vec
            batch.append(chunk_obj)
            
            if len(batch) >= 100:
                ReportChunk.objects.bulk_update(batch, ['embedding'], batch_size=100)
                batch = []
        
        if batch:
            ReportChunk.objects.bulk_update(batch, ['embedding'], batch_size=100)
        
        logger.info(f"Generated {len(vectors)} embeddings for report {report.id}")

    def _run_cnn_analysis(self, report: XRayReport) -> dict:
        """
        Run standalone CNN API prediction for image reports.

        This never raises and should not block the existing processing flow.
        """
        empty_result = {
            'cnn_status': XRayReport.CNNStatus.NOT_APPLICABLE,
            'cnn_label': '',
            'cnn_confidence': None,
            'cnn_conclusion': '',
        }

        if report.file_type != XRayReport.FileType.IMAGE:
            return empty_result

        if not report.file:
            return {
                'cnn_status': XRayReport.CNNStatus.FAILED,
                'cnn_label': '',
                'cnn_confidence': None,
                'cnn_conclusion': '',
            }

        client = CNNClient()
        prediction = client.predict_file(
            file_path=report.file.path,
            filename=report.original_filename,
        )

        # Keep processing resilient even when CNN sidecar is unavailable.
        if prediction.status != 'success':
            logger.warning(
                "CNN prediction unavailable for report %s: %s",
                report.id,
                prediction.error or prediction.status,
            )
            return {
                'cnn_status': prediction.status or XRayReport.CNNStatus.FAILED,
                'cnn_label': '',
                'cnn_confidence': None,
                'cnn_conclusion': '',
            }

        return {
            'cnn_status': XRayReport.CNNStatus.SUCCESS,
            'cnn_label': prediction.label,
            'cnn_confidence': prediction.confidence,
            'cnn_conclusion': prediction.conclusion,
        }
