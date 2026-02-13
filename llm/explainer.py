"""
Result explainer using Anthropic Claude API.
"""
import anthropic
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class ResultExplainer:
    """Uses Anthropic Claude for explaining financial results."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            # Fallback to local explainer if no key
            from .explainer_local import ResultExplainerLocal
            self.local_explainer = ResultExplainerLocal()
            self.use_local = True
        else:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.model = "claude-3-5-sonnet-20240620"
            self.system_prompt = self._load_prompt()
            self.use_local = False
            
    def _load_prompt(self) -> str:
        """Load explainer system prompt."""
        prompt_path = Path(__file__).parent.parent / "prompts" / "explainer.txt"
        try:
            with open(prompt_path, 'r') as f:
                return f.read()
        except:
            return "Explain business financial results clearly and professionally."
            
    def explain(self, user_question: str, metrics_result: Dict[str, Any]) -> str:
        """Generate natural language explanation of metrics results."""
        if self.use_local:
            return self.local_explainer.explain(user_question, metrics_result)
            
        try:
            metrics_text = json.dumps(metrics_result, indent=2)
            
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                system=self.system_prompt,
                messages=[
                    {
                        "role": "user", 
                        "content": f"User Question: {user_question}\n\nMetrics: {metrics_text}"
                    }
                ]
            )
            
            return message.content[0].text.strip()
            
        except Exception as e:
            from .explainer_local import ResultExplainerLocal
            return ResultExplainerLocal()._template_explain(metrics_result)
