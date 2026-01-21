# Core App Documentation

## 📖 Overview
The `core` app is the "Infrastructure Layer" of the backend. It contains the cross-cutting concerns that apply to every request: Security, Logging, and Rate Limiting. It is designed to be completely decoupled from business logic.

## 🛡️ PHI Sanitization (HIPAA Compliance)

The most critical component is the `RequestLoggingMiddleware` and its `PHILogFilter`.

### How it works:
1.  ** interception**: Middleware captures the response *after* the view has processed it.
2.  **Performance Calculation**: Calculates `duration_ms` (time taken).
3.  **Sanitization**: Before writing to `stdout`/file, the `PHILogFilter` runs regex replacements.

#### Redaction Regex List
*   **SSN**: `\b\d{3}-\d{2}-\d{4}\b` -> `[REDACTED]`
*   **Email**: `\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b` -> `[REDACTED]`
*   **API Keys**: `"api_key": "..."` -> `"api_key": "[REDACTED]"`

This ensures that even if a developer accidentally logs user data, the raw log files remain compliant.

## 🚦 Throttle Strategy

We implement a **Multi-Layered Defense** strategy using Django Rest Framework's throttling.

### Layer 1: Burst Protection (DDoS)
*   **Scope**: `burst`
*   **Rate**: `60/min`
*   **Applied to**: All authenticated endpoints.
*   **Goal**: Prevent script-kiddies from hammering the API.

### Layer 2: Resource Protection (Storage/Cost)
*   **Scope**: `upload`
*   **Rate**: `10/hour` (Customizable)
*   **Goal**: Prevent a single user from filling up the S3/Disk storage or racking up OCR costs.

### Layer 3: AI Cost Control
*   **Scope**: `ai`
*   **Rate**: `20/hour`
*   **Goal**: Gemini API calls are expensive. This limit ensures predictable billing.

## 🔐 Middleware Chain

```mermaid
graph TD
    A[Request] --> B[SecurityHeadersMiddleware]
    B --> C[SessionMiddleware]
    C --> D[AuthenticationMiddleware]
    D --> E[RequestLoggingMiddleware]
    E --> F[View Processing]
    F --> E
    E --> B
    B --> G[Response]
```
