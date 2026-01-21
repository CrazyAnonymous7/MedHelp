# Reports App Documentation

## 📖 Overview
The `reports` app is the operational core of MedHelp. It manages the entire lifecycle of medical documents: securely accepting uploads, orchestrating asynchronous AI processing, tracking analysis status, and generating professional PDF outputs.

## 🔄 Report Lifecycle State Machine

The core of the app is the `XRayReport` model, which acts as a state machine.

```mermaid
stateDiagram-v2
    [*] --> Pending: Upload
    Pending --> Processing: Celery Task Starts
    Processing --> Completed: Analysis Success
    Processing --> Failed: Error / Timeout
    
    state Processing {
        [*] --> ExtractText
        ExtractText --> Chunking
        Chunking --> Embedding
        Embedding --> [*]
    }
    
    Completed --> [*]
    Failed --> Pending: Retry Mechanism
```

### Async Task Pipeline (`tasks.py`)
To prevent HTTP timeouts when processing large medical PDFs, we use **Celery** with Redis.

1.  **Trigger**: `ReportUploadView` calls `process_report_task.delay(report_id)`.
2.  **Execution** (`ReportProcessingService`):
    *   **Step 1: Parse**: Uses `pdfplumber` or OCR to extract raw text.
    *   **Step 2: Chunk**: Splits text into 1000-character windows with 200-char overlap to preserve context during vector retrieval.
    *   **Step 3: Embed**: Calls the embedding model to convert text chunks into vector arrays.
    *   **Step 4: Persist**: Saves `ReportChunk` objects to the DB (PostgreSQL uses `pgvector`).

## 📄 PDF Generation Engine

The `pdf_generator.py` module is a custom engine built on **ReportLab**. It does *not* use HTML-to-PDF converters (like wkhtmltopdf) to ensure pixel-perfect rendering and hospital-grade reliability.

### Key Logic:
1.  **Canvas Setup**: Initializes an A4 canvas with MedHelp header/footer templates.
2.  **Dynamic Flow**: Uses `Platypus` (Page Layout and Typography Using Scripts) `Flowables` to stack elements (paragraphs, tables, images) vertically.
3.  **Markdown Rendering**: A custom helper `_format_text` parses simple markdown (bold `**`) into ReportLab XML tags (`<b>`) to ensure AI findings look professional.
4.  **Image Handling**: Reads the original uploaded X-ray image, resizes it maintaining aspect ratio, and embeds it at the top of the report.

## 🛡️ Security & Access Control

### Row-Level Security
The `IsReportOwner` permission class is strictly enforced on `ReportDetailView` and `ReportDownloadView`.
```python
def get_queryset(self):
    return XRayReport.objects.filter(user=self.request.user)
```
This ensures that even if a malicious user guesses a sequential ID, they receive a 404 (Not Found), effectively isolating patient data.

## 📡 API Reference

| Endpoint | Method | Status | Description |
| :--- | :--- | :--- | :--- |
| `/api/reports/upload` | `POST` | `201` | Upload PDF/Image. Triggers async task. |
| `/api/reports/{id}/status` | `GET` | `200` | Poll status (`processing` vs `completed`). |
| `/api/reports/{id}/download` | `GET` | `200` | Streams generated PDF binary. |
