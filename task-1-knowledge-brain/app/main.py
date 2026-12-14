
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer, CrossEncoder

# -----------------------------------
# Configure project paths
# -----------------------------------

TASK_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
RETRIEVAL_DIR = TASK_DIR / "retrieval"

sys.path.insert(0, str(RETRIEVAL_DIR))
sys.path.insert(0, str(APP_DIR))

from hybrid_retrieval_service import load_collection, search_hybrid
from bm25_service import load_chunks, create_bm25_index
from reranking_service import rerank_results, RERANKING_MODEL

from answer_generation_service import (
    generate_grounded_answer,
    create_insufficient_evidence_response
)

from model_adapter import get_model_adapter

from escalation_service import (
    create_escalation,
    list_escalations,
    update_escalation
)


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


# -----------------------------------
# Load services during startup
# -----------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Loading Knowledge Brain services...")

    app.state.embedding_model = SentenceTransformer(
        EMBEDDING_MODEL
    )

    app.state.reranker = CrossEncoder(
        RERANKING_MODEL,
        max_length=512
    )

    app.state.collection = load_collection()
    app.state.chunks = load_chunks()

    app.state.bm25_index = create_bm25_index(
        app.state.chunks
    )

    print("Knowledge Brain services loaded.")
    print("Vector records:", app.state.collection.count())
    print("BM25 chunks:", len(app.state.chunks))
    print("Cross-Encoder:", RERANKING_MODEL)

    yield


# -----------------------------------
# Initialize FastAPI
# -----------------------------------

app = FastAPI(
    title="AI Tech Consultant - Knowledge Brain",
    description=(
        "Grounded retrieval API for Brilliant Directories "
        "documentation with human escalation."
    ),
    version="1.1.0",
    lifespan=lifespan,
)


# -----------------------------------
# Request schemas
# -----------------------------------

class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class EscalationReviewRequest(BaseModel):
    status: Literal["resolved", "rejected"]
    reviewer_note: Optional[str] = Field(
        default=None,
        max_length=2000
    )


# -----------------------------------
# Health check API
# -----------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "knowledge-brain",
        "version": app.version
    }


# -----------------------------------
# Knowledge query API
# -----------------------------------

@app.post("/query")
def query_knowledge(request: QueryRequest):

    question = request.question.strip()

    if len(question) < 3:
        raise HTTPException(
            status_code=400,
            detail="Question must contain at least 3 characters."
        )

    # Step 1: Hybrid retrieval
    try:

        hybrid_results = search_hybrid(
            query=question,
            model=app.state.embedding_model,
            collection=app.state.collection,
            chunks=app.state.chunks,
            bm25_index=app.state.bm25_index
        )

        # Step 2: Cross-Encoder reranking
        results = rerank_results(
            query=question,
            results=hybrid_results,
            reranker=app.state.reranker,
            top_k=5
        )

    except Exception as error:

        print("Retrieval error:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Knowledge retrieval or reranking failed."
        )

    # Step 3: Prepare source citations
    sources = [
        {
            "citation": f"[{index}]",
            "title": result["title"],
            "source_url": result["source_url"],
            "chunk_index": result["chunk_index"],
            "content": result["content"],
            "retrieval_score": result["rrf_score"],
            "reranking_score": result["cross_encoder_score"]
        }
        for index, result in enumerate(results, start=1)
    ]

    # Step 4: Generate answer or handle insufficient evidence
    try:

        if not sources:

            answer_result = create_insufficient_evidence_response()

        else:

            # Local mock adapter: no external API cost
            model_adapter = get_model_adapter("mock")

            answer_result = generate_grounded_answer(
                question=question,
                sources=sources,
                model_adapter=model_adapter
            )

    except (ValueError, KeyError) as error:

        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed: {str(error)}"
        )

    # Step 5: Persist human escalation when required
    escalation_id = None

    if answer_result.get("escalation_required"):

        try:

            escalation = create_escalation(
                question=question,
                reason=answer_result.get(
                    "escalation_reason",
                    "The question requires human review."
                ),
                sources=[
                    {
                        "citation": source["citation"],
                        "title": source["title"],
                        "source_url": source["source_url"]
                    }
                    for source in sources
                ]
            )

            escalation_id = escalation["id"]

        except (OSError, ValueError) as error:

            print("Escalation storage error:", str(error))

            raise HTTPException(
                status_code=500,
                detail="Could not persist human escalation."
            )

    # Step 6: Return structured answer and evidence
    return {
        "question": question,
        **answer_result,
        "escalation_id": escalation_id,
        "sources": sources,
        "source_count": len(sources),
        "model_provider": "mock",
        "development_mode": True
    }


# -----------------------------------
# Human escalation APIs
# -----------------------------------

@app.get("/escalations")
def get_escalations(
    status: Optional[Literal["pending", "resolved", "rejected"]] = None
):

    records = list_escalations(status)

    return {
        "escalations": records,
        "count": len(records),
        "status_filter": status
    }


@app.patch("/escalations/{escalation_id}")
def review_escalation(
    escalation_id: str,
    request: EscalationReviewRequest
):

    try:

        record = update_escalation(
            escalation_id=escalation_id,
            status=request.status,
            reviewer_note=request.reviewer_note
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except (OSError, ValueError) as error:

        raise HTTPException(
            status_code=500,
            detail=f"Escalation review failed: {str(error)}"
        )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="Escalation not found."
        )

    return {
        "message": "Escalation review recorded.",
        "escalation": record
    }
