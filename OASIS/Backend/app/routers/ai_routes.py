"""Server-side proxy for HarborAI.

The browser must never receive the provider API key.  This route keeps the
credential on the server and returns only the assistant response.
"""

import os
import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(prefix="/ai", tags=["HarborAI"])
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
SYSTEM_PROMPT = (
    "You are HarborAI, an expert marine-science assistant. Provide concise, "
    "accurate answers about oceanography, taxonomy, otoliths, eDNA, and "
    "marine biodiversity. State uncertainty rather than inventing citations."
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4_000)
    temperature: float = Field(default=0.4, ge=0, le=1)


class ChatResponse(BaseModel):
    answer: str
    model: str


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="HarborAI is not configured")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    try:
        response = requests.post(
            OPENAI_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": request.message},
                ],
                "temperature": request.temperature,
                "max_tokens": 900,
            },
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="HarborAI provider is unavailable") from exc

    if not response.ok:
        raise HTTPException(status_code=502, detail="HarborAI provider request failed")

    try:
        answer = response.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="HarborAI returned an invalid response") from exc

    return ChatResponse(answer=answer, model=model)
