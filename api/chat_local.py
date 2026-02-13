"""
Chat endpoint using local LLM - NO API KEY REQUIRED
Works with Ollama or falls back to rule-based system
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from db.storage import DatabaseStorage
from engine.metrics import MetricsEngine
from llm.planner_local import QueryPlannerLocal
from llm.explainer_local import ResultExplainerLocal

router = APIRouter()

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    metrics: Dict[str, Any]
    query_plan: Dict[str, Any]
    mode: str  # 'ollama' or 'rule-based'

def get_db():
    """Get database instance."""
    return DatabaseStorage()

@router.post("/chat-local", response_model=ChatResponse)
async def chat_local(request: ChatRequest) -> ChatResponse:
    """
    Process natural language question using LOCAL LLM (free).
    
    Flow:
    1. User asks question
    2. Local LLM or rule-based system converts to query plan
    3. MetricsEngine calculates results (deterministic)
    4. Local LLM or template explains results
    
    No API key required!
    """
    db = get_db()
    
    try:
        # Initialize local LLM components
        planner = QueryPlannerLocal()
        explainer = ResultExplainerLocal()
        
        # Get database context
        date_range = db.get_date_range()
        context = {
            'earliest_date': date_range['earliest'],
            'latest_date': date_range['latest']
        }
        
        # Check if we have data
        if not date_range['earliest']:
            return ChatResponse(
                answer="I don't have any financial data yet. Please upload your CSV files first.",
                metrics={'error': 'No data available'},
                query_plan={'metric': 'none'},
                mode='template'
            )
        
        # Step 1: Plan query (Local LLM or rule-based)
        query_plan = planner.plan(request.question, context)
        
        # Step 2: Execute query (Deterministic calculations)
        metrics_engine = MetricsEngine(db)
        metrics_result = execute_query_plan(metrics_engine, query_plan)
        
        # Step 3: Explain results (Local LLM or template)
        explanation = explainer.explain(request.question, metrics_result)
        
        # Detect which mode was used
        try:
            import requests
            requests.get("http://localhost:11434", timeout=1)
            mode = "ollama"
        except:
            mode = "rule-based"
        
        return ChatResponse(
            answer=explanation,
            metrics=metrics_result,
            query_plan=query_plan,
            mode=mode
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")
    
    finally:
        db.close()

def execute_query_plan(engine: MetricsEngine, plan: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute query plan using MetricsEngine.
    All calculations are deterministic.
    """
    metric = plan.get('metric', 'summary')
    start_date = plan.get('start_date')
    end_date = plan.get('end_date')
    
    try:
        if metric == 'revenue':
            return engine.get_revenue(start_date, end_date)
        
        elif metric == 'expenses':
            return engine.get_expenses(start_date, end_date)
        
        elif metric == 'profit':
            return engine.get_profit(start_date, end_date)
        
        elif metric == 'profit_margin':
            return engine.get_profit_margin(start_date, end_date)
        
        elif metric == 'summary':
            return engine.get_summary(start_date, end_date)
        
        elif metric == 'top_revenue_categories':
            limit = plan.get('limit', 5)
            return engine.get_top_revenue_categories(limit, start_date, end_date)
        
        elif metric == 'top_expense_categories':
            limit = plan.get('limit', 5)
            return engine.get_top_expense_categories(limit, start_date, end_date)
        
        elif metric == 'trend':
            return engine.get_trend(
                plan.get('trend_metric', 'profit'),
                start_date,
                end_date
            )
        
        elif metric == 'comparison':
            return engine.get_comparison(
                plan.get('compare_metric', 'revenue'),
                plan.get('period1_start'),
                plan.get('period1_end'),
                plan.get('period2_start'),
                plan.get('period2_end')
            )
        
        else:
            return engine.get_summary(start_date, end_date)
    
    except Exception as e:
        return {
            'error': f'Failed to calculate metrics: {str(e)}',
            'metric': metric
        }