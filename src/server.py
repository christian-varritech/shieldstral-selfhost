"""
Shieldstral Moderation Server
High-throughput inference server with dynamic batching
"""

import os
import time
import logging
from typing import Optional, Dict, List
from dataclasses import dataclass
import json

from vllm import LLM, SamplingParams
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Shieldstral Moderation API")

@dataclass
class ModerationResult:
    safe: bool
    categories: Dict[str, float]
    confidence: float
    model_version: str

class ModerationRequest(BaseModel):
    text: str
    image_url: Optional[str] = None
    categories: Optional[List[str]] = None

class ModerationResponse(BaseModel):
    safe: bool
    categories: Dict[str, float]
    confidence: float
    processing_time_ms: float

# Initialize vLLM engine
MODEL_PATH = os.getenv("MODEL_PATH", "mistralai/Shieldstral-3B")
TENSOR_PARALLEL_SIZE = int(os.getenv("TENSOR_PARALLEL_SIZE", "1"))

logger.info(f"Loading model: {MODEL_PATH}")
llm = LLM(
    model=MODEL_PATH,
    tensor_parallel_size=TENSOR_PARALLEL_SIZE,
    max_num_batched_tokens=8192,
    gpu_memory_utilization=0.85,
    dtype="float16"
)

sampling_params = SamplingParams(
    temperature=0.0,
    max_tokens=64,
    top_p=1.0
)

def parse_moderation_response(text: str) -> ModerationResult:
    """Parse Shieldstral output into structured moderation result"""
    try:
        # Expected format: {"safe": true, "categories": {...}, "confidence": 0.94}
        result = json.loads(text.strip())
        return ModerationResult(
            safe=result.get("safe", True),
            categories=result.get("categories", {}),
            confidence=result.get("confidence", 0.0),
            model_version="shieldstral-3b-v1"
        )
    except json.JSONDecodeError:
        # Fallback: heuristic parsing
        safe = "unsafe" not in text.lower()
        return ModerationResult(
            safe=safe,
            categories={"fallback": 1.0},
            confidence=0.5,
            model_version="shieldstral-3b-v1"
        )

@app.get("/health")
async def health_check():
    return {"status": "healthy", "model": MODEL_PATH}

@app.get("/ready")
async def readiness_check():
    return {"status": "ready"}

@app.post("/v1/moderate", response_model=ModerationResponse)
async def moderate_content(request: ModerationRequest):
    """
    Moderate text (and optionally image) content using Shieldstral
    """
    start_time = time.time()
    
    try:
        # Build prompt
        prompt = f"[MODERATE] Text: {request.text}"
        if request.image_url:
            prompt += f" | Image: {request.image_url}"
        
        # Run inference
        outputs = llm.generate([prompt], sampling_params)
        result = parse_moderation_response(outputs[0].outputs[0].text)
        
        processing_time = (time.time() - start_time) * 1000
        
        return ModerationResponse(
            safe=result.safe,
            categories=result.categories,
            confidence=result.confidence,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"Moderation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/batch-moderate")
async def batch_moderate(requests: List[ModerationRequest]):
    """
    Batch moderate multiple content items (up to 64)
    """
    if len(requests) > 64:
        raise HTTPException(status_code=400, detail="Max batch size is 64")
    
    start_time = time.time()
    
    prompts = []
    for req in requests:
        prompt = f"[MODERATE] Text: {req.text}"
        if req.image_url:
            prompt += f" | Image: {req.image_url}"
        prompts.append(prompt)
    
    outputs = llm.generate(prompts, sampling_params)
    
    results = []
    for output in outputs:
        result = parse_moderation_response(output.outputs[0].text)
        results.append({
            "safe": result.safe,
            "categories": result.categories,
            "confidence": result.confidence
        })
    
    processing_time = (time.time() - start_time) * 1000
    
    return {
        "results": results,
        "batch_size": len(requests),
        "processing_time_ms": processing_time,
        "avg_time_per_request": processing_time / len(requests)
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
