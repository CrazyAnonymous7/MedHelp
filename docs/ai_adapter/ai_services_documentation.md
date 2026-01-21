# AI Adapter App Documentation

## 📖 Overview
The `ai_adapter` app acts as the "Decision Brain" of the system. It abstracts away the complexity of the underlying RAG engine and determines *how* to analyze a specific medical case based on the input data type.

## 🧠 Analysis Strategy (The "Vision vs. Text" Branch)

One of the most complex parts of the system is the decision logic in `analyze_report`.

```mermaid
graph TD
    A[Start Analysis] --> B{File Type?}
    
    B -- PDF Document --> C[Text Pipeline]
    C --> D[Retrieve ALL Text Chunks]
    D --> E[Send to Gemini Pro (Text)]
    E --> F[Generate Structured JSON]
    
    B -- JPEG/PNG Image --> G[Vision Pipeline]
    G --> H[Load Image Binary]
    H --> I[Send to Gemini Pro Vision]
    I --> F
    
    F --> J[Validate JSON Schema]
    J --> K[Calculate Confidence Score]
    K --> L[Save Analysis]
```

### 1. Vision Analysis (`_analyze_image`)
*   **Trigger**: File type is Image.
*   **Model**: Gemini 1.5 Pro (Vision capability enabled).
*   **Prompt**: Specifically engineered to focus on **visual anomalies** (nodules, opacities, cardiac silhouette).
*   **Why**: Standard OCR fails on X-rays; the model must "see" the pixels to identify medical conditions.

### 2. Text Analysis (`_analyze_text`)
*   **Trigger**: File type is PDF.
*   **Model**: Gemini 1.5 Flash/Pro (Text optimization).
*   **Logic**: Uses a "Full Context" strategy. Instead of retrieving top-k chunks (like in Q&A), it feeds the *entire* document text to the LLM to ensure no finding is missed in the summary.

## 🤖 Q&A Logic (Retrieval Augmented Generation)

When a user asks a question, the flow changes to a standard RAG pipeline to minimize latency and token costs.

```mermaid
sequenceDiagram
    participant U as User
    participant View as AskView
    participant DB as VectorDB
    participant LLM as Gemini
    
    U->>View: Question: "Is there pneumonia?"
    View->>DB: Vector Search (Question Embedding)
    DB-->>View: Top 6 Relevant Chunks
    View->>LLM: System Prompt + Context(Chunks) + Question
    LLM-->>View: Answer with Citations [1]
    View-->>U: Final Answer
```

## ⚠️ Safety & Disclaimers
Medical AI requires strict safeguards. The `services.py` module enforces:
1.  **System Prompt Guardrails**: The LLM is instructed to "never diagnose" and "always use cautious language."
2.  **Hardcoded Disclaimers**: The `get_disclaimer()` function appends a legal text block to every single AI output, independent of what the model generates.
3.  **JSON Validation**: If the LLM generates malformed JSON (hallucination), the `validate_analysis_output` utility catches it and triggers a graceful fallback or retry.
