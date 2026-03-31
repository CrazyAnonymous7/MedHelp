# MedHelp System Architecture

## 🚀 System Overview

The MedHelp platform is a distributed, service-oriented system designed for the secure, scalable, and intelligent analysis of medical imaging data. It leverages a modern Event-Driven Architecture (EDA) to handle heavy computational loads (PDF parsing, OCR, Vector Embedding) asynchronously without blocking the user interface.

## 🏗️ High-Level Architecture

```mermaid
graph TD
    Client[React Frontend] -->|REST API| LB[Load Balancer / Nginx]
    LB -->|HTTPS| Backend[Django Backend]
    
    subgraph "Application Layer"
        Backend --> Users[Users App]
        Backend --> Reports[Reports App]
        Backend --> AI[AI Adapter]
    end
    
    subgraph "Processing Layer (Async)"
        Backend -->|Tasks| Redis[Redis Broker]
        Redis --> Worker[Celery Workers]
        Worker -->|PDF Extraction| RAG[RAG Engine]
        Worker -->|Vectorize| Embed[Embedding Service]
    end
    
    subgraph "Intelligence Layer"
        AI -->|Generate| Gemini[Gemini 2.5 Pro]
        RAG -->|Retrieval| Gemini
        Backend -->|Image only: HTTP /predict| CNN[CNN Sidecar Flask API]
    end
    
    subgraph "Data Layer"
        Backend --> DB[(PostgreSQL)]
        Worker --> DB
    end
```

## 📂 Documentation Index

| Component | Focus Area | Key Technical Concepts |
| :--- | :--- | :--- |
| **[Users](users/users_documentation.md)** | **Identity** | JWT, Custom User Model, Profile Separation |
| **[Reports](reports/reports_documentation.md)** | **Operations** | State Machines, Celery Tasks, ReportLab PDF generation |
| **[CNN Integration](cnn-integration.md)** | **Additive Inference** | Sidecar HTTP contract, report storage fields, failure isolation |
| **[AI Adapter](ai_adapter/ai_services_documentation.md)** | **Intelligence** | Vision vs. Text Strategy, Prompt Engineering, Safety Guardrails |
| **[RAG Engine](rag_engine/rag_engine_documentation.md)** | **Algorithm** | Hybrid Search (Cosine+Keyword), Recursive Chunking, Retry Logic |
| **[Core](core/core_documentation.md)** | **Infrastructure** | PHI Sanitization (Regex), Rate Limiting (Throttling Layers), Middleware Chains |

## 📐 Design Principles

### 1. Separation of Concerns
*   **Core**: Handles infrastructure (security, logging).
*   **Apps**: Handle distinct business domains (Users = Identity, Reports = Data).
*   **Engines**: Handle pure logic (RAG Engine has no DB dependencies, it's a pure library).

### 2. Async-First
Any operation taking >200ms (PDF parsing, AI generation) is offloaded to **Celery**. The frontend polls for status updates, ensuring the UI never freezes.

### 3. Security by Design
*   **HIPAA**: Logs are sanitized at the middleware level.
*   **Isolation**: Every database query is scoped by `user_id`.
*   **Defense in Depth**: WAF -> Nginx -> Django Security Middleware -> View Throttling -> Permission Classes.

## 🧠 Additive CNN Sidecar

The CNN service is integrated as a **separate sidecar** under `files/` and is called over HTTP from Django (`backend/apps/reports/cnn_client.py`).

- Gemini remains the primary analysis pipeline.
- CNN runs for image uploads only.
- CNN failures are isolated and do not block report processing.
- Full integration details: [CNN Integration Guide](cnn-integration.md).
