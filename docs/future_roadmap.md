# MedHelp Technical Roadmap & Future Scope

This document outlines the planned technical evolution of the MedHelp platform. While the current Phase 1 implementation relies on cloud-based Gemini Vision APIs for rapid prototyping and high availability, **Phase 2 represents a fundamental shift towards privacy-first, on-premise capabilities and real-time bidirectional communication.**

## 1. Local AI Transition: Llama 3 & Custom CNNs
**Current Gap**: The current system relies on generalized cloud models (Gemini Pro Vision). While powerful, they occasionally hallucinate on specialized radiologic data and raise data sovereignty concerns.

**Future Architecture (Phase 2)**:
*   **Fine-Tuned Llama 3 (8B/70B)**: We will replace the generic conversational engine with a locally hosted Llama 3 model, fine-tuned specifically on the *MIMIC-CXR* dataset. This ensures the language model speaks "radiologist" natively.
*   **Specialized CNN Ensembles**:
    *   Instead of generic vision transformers, we will deploy a custom **Convolutional Neural Network (CNN)** (e.g., DenseNet-121 or ResNet-50) trained explicitly for multi-label pathology classification (Pneumonia, Effusion, Infiltration).
    *   **Rationale**: Specialized CNNs provide superior accuracy for pixel-level anomaly detection in grayscale medical imaging compared to general-purpose multimodal models.
*   **Quantization**: Models will be quantized (4-bit/8-bit) to run efficiently on hospital-grade edge servers without requiring massive cloud clusters.

## 2. Real-Time Communication: WebSockets (Django Channels)
**Current Gap**: The system currently uses *Short Polling* (client asks "is it done?" every 2 seconds). This adds unnecessary network overhead and latency.

**Future Architecture (Phase 2)**:
*   **Django Channels Integration**: We will upgrade the backend to support persistent WebSocket connections using `ASGI` (Asynchronous Server Gateway Interface) alongside the existing `WSGI`.
*   **Event-Driven Push**:
    1.  User Uploads X-Ray -> Server accepts task.
    2.  User subscribes to `ws://reports/analysis/{id}/`.
    3.  As the AI pipeline processes the image (Preprocessing -> CNN Inference -> RAG Lookup -> Summarization), the server **pushes** live status updates and partial tokens to the client.
    4.  **Benefit**: Instantaneous feedback, zero polling overhead, and a "streaming" chat experience similar to ChatGPT.

## 3. Advanced Governance: Doctor-in-the-Loop
**Current Gap**: AI output is currently advisory. There is no cryptographic proof of doctor review.

**Future Architecture (Phase 2)**:
*   **Digital Signatures**: Implementing a PKI (Public Key Infrastructure) where authorized doctors sign the JSON payload of the approved report.
*   **Audit Trails**: Immutable logs of *Original AI Output* vs. *Doctor Edited Output* to track model drift and accuracy over time.

## 4. Enhanced RAG with Hybrid Search
**Current Gap**: RAG retrieval is static.

**Future Architecture (Phase 2)**:
*   **Reranking Cross-Encoders**: Adding a "Reranker" model (e.g., BGE-Reranker) that scores the top 50 retrieved documents to meticulously sort them by relevance before sending them to the LLM.
*   **GraphRAG**: Implementing a Knowledge Graph approach where medical concepts are linked (e.g., "Pneumonia" --causes--> "Opacification"), allowing the AI to "reason" across related documents rather than just matching keywords.
