"""
Query planner using local LLM (Ollama) - NO API KEY REQUIRED
Install Ollama: https://ollama.ai
Then run: ollama pull llama3.2
"""
import json
import requests
from typing import Dict, Any
from pathlib import Path

class QueryPlannerLocal:
    """Uses local Ollama LLM for query planning - completely free."""
    
    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load planner system prompt."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "planner.txt"
        try:
            with open(prompt_path, 'r') as f:
                return f.read()
        except:
            return """You are a query planner. Convert user questions to JSON with: metric, start_date, end_date, filters.
Available metrics: revenue, expenses, profit, summary, top_revenue_categories, top_expense_categories.
Respond with ONLY JSON, no other text."""
    
    def plan(self, user_question: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Convert user question to structured query plan using local LLM.
        """
        context_str = ""
        if context and context.get('earliest_date') and context.get('latest_date'):
            context_str = f"\n\nAvailable data range: {context['earliest_date']} to {context['latest_date']}"
        
        prompt = f"{self.system_prompt}\n\nUser Question: {user_question}{context_str}"
        
        try:
            # Call local Ollama API
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=30
            )
            
            if response.status_code != 200:
                raise Exception(f"Ollama API error: {response.status_code}")
            
            result = response.json()
            response_text = result.get('response', '{}').strip()
            
            # Clean and parse JSON
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            query_plan = json.loads(response_text.strip())
            
            # Validate and fill defaults
            if 'metric' not in query_plan:
                query_plan['metric'] = 'summary'
            
            for field in ['start_date', 'end_date', 'period1_start', 'period1_end', 'period2_start', 'period2_end']:
                if field not in query_plan:
                    query_plan[field] = None
            
            if 'filters' not in query_plan:
                query_plan['filters'] = []
            
            if 'limit' not in query_plan:
                query_plan['limit'] = 5
            
            return query_plan
            
        except requests.exceptions.ConnectionError:
            # Ollama not running - use rule-based fallback
            return self._rule_based_planning(user_question)
        except Exception as e:
            return self._rule_based_planning(user_question)
    
    def _rule_based_planning(self, question: str) -> Dict[str, Any]:
        """
        Fallback rule-based query planning (no LLM needed).
        Simple keyword matching.
        """
        question_lower = question.lower()
        
        # Detect metric
        metric = 'summary'
        if 'revenue' in question_lower or 'income' in question_lower or 'sales' in question_lower:
            metric = 'revenue'
        elif 'expense' in question_lower or 'cost' in question_lower or 'spending' in question_lower:
            metric = 'expenses'
        elif 'profit' in question_lower:
            metric = 'profit'
        elif 'margin' in question_lower:
            metric = 'profit_margin'
        elif 'top' in question_lower and 'categor' in question_lower:
            if 'expense' in question_lower:
                metric = 'top_expense_categories'
            else:
                metric = 'top_revenue_categories'
        elif 'compare' in question_lower or 'comparison' in question_lower:
            metric = 'comparison'
        elif 'trend' in question_lower:
            metric = 'trend'
        
        # Detect dates (simple rules)
        start_date = None
        end_date = None
        
        from datetime import datetime, timedelta
        from dateutil.relativedelta import relativedelta
        
        today = datetime.now()
        
        if 'last month' in question_lower:
            last_month = today - relativedelta(months=1)
            start_date = f"{last_month.year}-{last_month.month:02d}-01"
            if last_month.month == 12:
                end_date = f"{last_month.year}-12-31"
            else:
                next_month = datetime(last_month.year, last_month.month + 1, 1)
                end_date = (next_month - timedelta(days=1)).strftime('%Y-%m-%d')
        
        elif 'this month' in question_lower or 'current month' in question_lower:
            start_date = f"{today.year}-{today.month:02d}-01"
            end_date = today.strftime('%Y-%m-%d')
        
        elif 'last year' in question_lower:
            start_date = f"{today.year - 1}-01-01"
            end_date = f"{today.year - 1}-12-31"
        
        elif 'this year' in question_lower or 'ytd' in question_lower or 'year to date' in question_lower:
            start_date = f"{today.year}-01-01"
            end_date = today.strftime('%Y-%m-%d')
        
        elif 'q1' in question_lower:
            year = today.year
            if '2024' in question_lower:
                year = 2024
            elif '2025' in question_lower:
                year = 2025
            start_date = f"{year}-01-01"
            end_date = f"{year}-03-31"
        
        elif 'q2' in question_lower:
            year = today.year
            if '2024' in question_lower:
                year = 2024
            start_date = f"{year}-04-01"
            end_date = f"{year}-06-30"
        
        elif 'q3' in question_lower:
            year = today.year
            if '2024' in question_lower:
                year = 2024
            start_date = f"{year}-07-01"
            end_date = f"{year}-09-30"
        
        elif 'q4' in question_lower:
            year = today.year
            if '2024' in question_lower:
                year = 2024
            start_date = f"{year}-10-01"
            end_date = f"{year}-12-31"
        
        return {
            'metric': metric,
            'start_date': start_date,
            'end_date': end_date,
            'period1_start': None,
            'period1_end': None,
            'period2_start': None,
            'period2_end': None,
            'filters': [],
            'limit': 5
        }