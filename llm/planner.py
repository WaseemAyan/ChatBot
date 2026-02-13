"""
Query planner using Anthropic Claude API.
"""
import anthropic
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class QueryPlanner:
    """Uses Anthropic Claude for query planning."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            # Fallback to local planner if no key
            from .planner_local import QueryPlannerLocal
            self.local_planner = QueryPlannerLocal()
            self.use_local = True
        else:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.model = "claude-3-5-sonnet-20240620"
            self.system_prompt = self._load_prompt()
            self.use_local = False
    
    def _load_prompt(self) -> str:
        """Load planner system prompt."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "planner.txt"
        try:
            with open(prompt_path, 'r') as f:
                return f.read()
        except:
            return "Convert user financial questions to structured JSON query plans."
    
    def plan(self, user_question: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Convert user question to structured query plan."""
        if self.use_local:
            return self.local_planner.plan(user_question, context)
            
        context_str = ""
        if context and context.get('earliest_date') and context.get('latest_date'):
            context_str = f"\n\nAvailable data range: {context['earliest_date']} to {context['latest_date']}"
        
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                system=self.system_prompt,
                messages=[
                    {"role": "user", "content": f"User Question: {user_question}{context_str}"}
                ]
            )
            
            response_text = message.content[0].text.strip()
            
            # Extract JSON if wrapped in markdown
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
                
            query_plan = json.loads(response_text)
            
            # Defaults
            if 'metric' not in query_plan: query_plan['metric'] = 'summary'
            for field in ['start_date', 'end_date', 'period1_start', 'period1_end', 'period2_start', 'period2_end']:
                if field not in query_plan: query_plan[field] = None
                
            return query_plan
            
        except Exception as e:
            # Fallback to rule-based or local if Claude fails
            from .planner_local import QueryPlannerLocal
            return QueryPlannerLocal()._rule_based_planning(user_question)
