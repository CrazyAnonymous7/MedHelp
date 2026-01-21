# RAG Engine Documentation

## 📖 Overview
The `rag_engine` is a low-level utility library that powers the platform's intelligence. It manages the connection to Google's Gemini API, handles vector embedding arithmetic, and implements the chunking logic required for processing long documents.

## 🧠 Retrieval Algorithm (Hybrid Search)

The core of our RAG implementation (`retrieval.py`) uses a **weighted hybrid search** to ensure high recall.

$$ Score = (0.7 \times VectorSimilarity) + (0.3 \times KeywordOverlap) $$

### 1. Vector Similarity (Cosine)
Measures the semantic meaning.
```python
def _cosine(a, b):
    # Standard dot product over magnitude
    return dot(a, b) / (norm(a) * norm(b))
```

### 2. Keyword Overlap
Ensures exact matches (like "nodule in upper lobe") are prioritized even if the vector semantics drift slightly.
```python
def _keyword_score(text, query):
    # intersection of significant words (> 2 chars)
    intersection / len(query_words)
```

## 🧩 Chunking Strategy

Implements **Recursive Character Splitting** optimized for medical texts.
- **Chunk Size**: 1000 characters (approx 20-25 lines).
- **Overlap**: 200 characters.
    - *Why?* Prevents sentences from being cut in half at the boundary. Crucial for medical context (e.g., "NO signs of... cancer" split into "NO signs of" and "cancer" would be disastrous).

## 📡 Gemini Client Resilience

The `GeminiClient` wrapper is built for production reliability.

### Retry Logic (Exponential Backoff)
Google's API can return `429 Too Many Requests` or `503 Service Unavailable`.
- **Attempt 1**: Immediate.
- **Attempt 2**: Wait 30s.
- **Attempt 3**: Wait 60s.
- **Final**: Raise `GeminiError`.

### Safety Filters
We explicitly configure safety settings strictly for a medical context:
- `HARM_CATEGORY_DANGEROUS_CONTENT`: **BLOCK_MEDIUM_AND_ABOVE**.
- This prevents the model from generating harmful advice while allowing it to discuss "dangerous" topics like cancer/disease in a clinical context.
