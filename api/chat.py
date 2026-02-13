"""
Chat endpoint using Claude API.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from db.storage import DatabaseStorage
from engine.metrics import MetricsEngine
from llm.planner import QueryPlanner
from llm.explainer import ResultExplainer

router = APIRouter()

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    metrics: Dict[str, Any]
    query_plan: Dict[str, Any]
    mode: str  # 'claude' or 'fallback'

def get_db():
    """Get database instance."""
    return DatabaseStorage()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Process natural language question using Claude (Cloud)."""
    db = get_db()
    
    try:
        planner = QueryPlanner()
        explainer = ResultExplainer()
        
        # Get database context
        date_range = db.get_date_range()
        context = {
            'earliest_date': date_range['earliest'],
            'latest_date': date_range['latest']
        }
        
        if not date_range['earliest']:
            return ChatResponse(
                answer="I don't have any financial data yet. Please upload your CSV files first.",
                metrics={'error': 'No data available'},
                query_plan={'metric': 'none'},
                mode='fallback'
            )
            
        # 1. Plan
        query_plan = planner.plan(request.question, context)
        
        # 2. Execute
        metrics_engine = MetricsEngine(db)
        from .chat_local import execute_query_plan
        metrics_result = execute_query_plan(metrics_engine, query_plan)
        
        # 3. Explain
        explanation = explainer.explain(request.question, metrics_result)
        
        mode = "claude" if not planner.use_local else "fallback"
        
        return ChatResponse(
            answer=explanation,
            metrics=metrics_result,
            query_plan=query_plan,
            mode=mode
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")
    finally:
        db.close()
