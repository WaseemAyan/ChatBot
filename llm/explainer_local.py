"""
Result explainer using local LLM (Ollama) - NO API KEY REQUIRED
"""
import json
import requests
from typing import Dict, Any
from pathlib import Path

class ResultExplainerLocal:
    """Uses local Ollama LLM for explanations - completely free."""
    
    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.system_prompt = self._load_prompt()
    
    def _load_prompt(self) -> str:
        """Load explainer system prompt."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "explainer.txt"
        try:
            with open(prompt_path, 'r') as f:
                return f.read()
        except:
            return """You are a financial analyst explaining business metrics.
Be clear, concise, and professional. Use proper currency formatting.
Only use the provided numbers - do not make up data."""
    
    def explain(self, user_question: str, metrics_result: Dict[str, Any]) -> str:
        """
        Generate natural language explanation of metrics results using local LLM.
        """
        try:
            metrics_text = json.dumps(metrics_result, indent=2)
            
            prompt = f"""{self.system_prompt}

User Question: {user_question}

Calculated Metrics (DO NOT recalculate, just explain):
{metrics_text}

Provide a clear explanation of these results."""
            
            # Call local Ollama API
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30
            )
            
            if response.status_code != 200:
                raise Exception(f"Ollama API error: {response.status_code}")
            
            result = response.json()
            explanation = result.get('response', '').strip()
            
            return explanation if explanation else self._template_explain(metrics_result)
            
        except requests.exceptions.ConnectionError:
            # Ollama not running - use template-based fallback
            return self._template_explain(metrics_result)
        except Exception as e:
            return self._template_explain(metrics_result)
    
    def _template_explain(self, metrics_result: Dict[str, Any]) -> str:
        """
        Template-based explanation (no LLM needed).
        Works even without any LLM installed.
        """
        metric_type = metrics_result.get('metric', 'unknown')
        
        if metric_type == 'revenue':
            total = metrics_result.get('total', 0)
            start = metrics_result.get('start_date', 'N/A')
            end = metrics_result.get('end_date', 'N/A')
            
            explanation = f"Your total revenue from {start} to {end} was ${total:,.2f}."
            
            categories = metrics_result.get('top_categories', [])
            if categories:
                explanation += f"\n\nTop revenue categories:\n"
                for i, cat in enumerate(categories[:3], 1):
                    explanation += f"{i}. {cat['category']}: ${cat['total']:,.2f}\n"
            
            return explanation
        
        elif metric_type == 'expenses':
            total = metrics_result.get('total', 0)
            start = metrics_result.get('start_date', 'N/A')
            end = metrics_result.get('end_date', 'N/A')
            
            explanation = f"Your total expenses from {start} to {end} were ${total:,.2f}."
            
            categories = metrics_result.get('top_categories', [])
            if categories:
                explanation += f"\n\nTop expense categories:\n"
                for i, cat in enumerate(categories[:3], 1):
                    explanation += f"{i}. {cat['category']}: ${cat['total']:,.2f}\n"
            
            return explanation
        
        elif metric_type == 'profit':
            profit = metrics_result.get('profit', 0)
            revenue = metrics_result.get('revenue', 0)
            expenses = metrics_result.get('expenses', 0)
            start = metrics_result.get('start_date', 'N/A')
            end = metrics_result.get('end_date', 'N/A')
            
            margin = (profit / revenue * 100) if revenue > 0 else 0
            
            return f"""From {start} to {end}:
- Revenue: ${revenue:,.2f}
- Expenses: ${expenses:,.2f}
- Profit: ${profit:,.2f}
- Profit Margin: {margin:.1f}%"""
        
        elif metric_type == 'summary':
            revenue = metrics_result.get('revenue', 0)
            expenses = metrics_result.get('expenses', 0)
            profit = metrics_result.get('profit', 0)
            margin = metrics_result.get('profit_margin_percent', 0)
            txn_count = metrics_result.get('transaction_count', 0)
            
            return f"""Financial Summary:
- Total Revenue: ${revenue:,.2f}
- Total Expenses: ${expenses:,.2f}
- Total Profit: ${profit:,.2f}
- Profit Margin: {margin:.1f}%
- Total Transactions: {txn_count}"""
        
        elif metric_type == 'top_revenue_categories':
            categories = metrics_result.get('categories', [])
            explanation = "Top Revenue Categories:\n\n"
            for i, cat in enumerate(categories, 1):
                explanation += f"{i}. {cat['category']}: ${cat['total']:,.2f}\n"
            return explanation
        
        elif metric_type == 'top_expense_categories':
            categories = metrics_result.get('categories', [])
            explanation = "Top Expense Categories:\n\n"
            for i, cat in enumerate(categories, 1):
                explanation += f"{i}. {cat['category']}: ${cat['total']:,.2f}\n"
            return explanation
        
        elif metric_type == 'comparison':
            metric_name = metrics_result.get('metric', 'value')
            p1 = metrics_result.get('period1', {})
            p2 = metrics_result.get('period2', {})
            change = metrics_result.get('change', 0)
            percent_change = metrics_result.get('percent_change', 0)
            
            direction = "increased" if change > 0 else "decreased" if change < 0 else "remained the same"
            
            return f"""Comparison of {metric_name}:

Period 1 ({p1.get('start')} to {p1.get('end')}): ${p1.get('value', 0):,.2f}
Period 2 ({p2.get('start')} to {p2.get('end')}): ${p2.get('value', 0):,.2f}

Change: ${abs(change):,.2f} ({abs(percent_change):.1f}%)
The {metric_name} {direction} by {abs(percent_change):.1f}%."""
        
        else:
            return f"Results: {json.dumps(metrics_result, indent=2)}"