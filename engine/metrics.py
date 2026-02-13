"""
Metrics engine for calculating financial metrics.
All calculations are deterministic and done in Python/SQL.
"""
from typing import Dict, Any, Optional, List
from db.storage import DatabaseStorage
from .time_utils import TimeUtils

class MetricsEngine:
    """
    Calculates financial metrics deterministically.
    NO calculations in LLM - all done here.
    """
    
    def __init__(self, db: DatabaseStorage):
        self.db = db
    
    def get_revenue(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Get revenue for date range with breakdown."""
        total = self.db.get_revenue(start_date, end_date)
        
        # Get top categories
        categories = self.db.get_top_categories('revenue', limit=5, 
                                                start_date=start_date, 
                                                end_date=end_date)
        
        return {
            'total': round(total, 2),
            'start_date': start_date,
            'end_date': end_date,
            'top_categories': categories,
            'metric': 'revenue'
        }
    
    def get_expenses(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Get expenses for date range with breakdown."""
        total = self.db.get_expenses(start_date, end_date)
        
        # Get top categories
        categories = self.db.get_top_categories('expense', limit=5,
                                                start_date=start_date,
                                                end_date=end_date)
        
        return {
            'total': round(total, 2),
            'start_date': start_date,
            'end_date': end_date,
            'top_categories': categories,
            'metric': 'expenses'
        }
    
    def get_profit(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Calculate profit (revenue - expenses) for date range."""
        revenue = self.db.get_revenue(start_date, end_date)
        expenses = self.db.get_expenses(start_date, end_date)
        profit = revenue - expenses
        
        return {
            'profit': round(profit, 2),
            'revenue': round(revenue, 2),
            'expenses': round(expenses, 2),
            'start_date': start_date,
            'end_date': end_date,
            'metric': 'profit'
        }
    
    def get_profit_margin(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Calculate profit margin percentage."""
        revenue = self.db.get_revenue(start_date, end_date)
        expenses = self.db.get_expenses(start_date, end_date)
        profit = revenue - expenses
        
        margin = (profit / revenue * 100) if revenue > 0 else 0
        
        return {
            'margin_percent': round(margin, 2),
            'profit': round(profit, 2),
            'revenue': round(revenue, 2),
            'start_date': start_date,
            'end_date': end_date,
            'metric': 'profit_margin'
        }
    
    def get_trend(self, metric: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Get daily trend for a metric."""
        daily = self.db.get_daily_totals(start_date, end_date)
        
        if metric == 'revenue':
            values = [d['revenue'] for d in daily]
        elif metric == 'expenses':
            values = [d['expenses'] for d in daily]
        else:  # profit
            values = [d['profit'] for d in daily]
        
        # Calculate trend
        if len(values) >= 2:
            avg_change = (values[-1] - values[0]) / len(values) if len(values) > 1 else 0
            trend_direction = 'up' if avg_change > 0 else 'down' if avg_change < 0 else 'flat'
        else:
            avg_change = 0
            trend_direction = 'insufficient_data'
        
        return {
            'metric': metric,
            'daily_data': daily,
            'trend_direction': trend_direction,
            'avg_daily_change': round(avg_change, 2),
            'start_date': start_date,
            'end_date': end_date
        }
    
    def get_comparison(self, metric: str, period1_start: str, period1_end: str,
                       period2_start: str, period2_end: str) -> Dict[str, Any]:
        """Compare a metric across two time periods."""
        if metric == 'revenue':
            val1 = self.db.get_revenue(period1_start, period1_end)
            val2 = self.db.get_revenue(period2_start, period2_end)
        elif metric == 'expenses':
            val1 = self.db.get_expenses(period1_start, period1_end)
            val2 = self.db.get_expenses(period2_start, period2_end)
        else:  # profit
            val1 = self.db.get_profit(period1_start, period1_end)
            val2 = self.db.get_profit(period2_start, period2_end)
        
        change = val2 - val1
        percent_change = (change / val1 * 100) if val1 != 0 else 0
        
        return {
            'metric': metric,
            'period1': {
                'start': period1_start,
                'end': period1_end,
                'value': round(val1, 2)
            },
            'period2': {
                'start': period2_start,
                'end': period2_end,
                'value': round(val2, 2)
            },
            'change': round(change, 2),
            'percent_change': round(percent_change, 2)
        }
    
    def get_summary(self, start_date: Optional[str] = None, 
                    end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get overall financial summary."""
        # Use all data if dates not specified
        if not start_date or not end_date:
            date_range = self.db.get_date_range()
            start_date = date_range['earliest']
            end_date = date_range['latest']
        
        if not start_date or not end_date:
            return {
                'error': 'No data available',
                'metric': 'summary'
            }
        
        revenue = self.db.get_revenue(start_date, end_date)
        expenses = self.db.get_expenses(start_date, end_date)
        profit = revenue - expenses
        margin = (profit / revenue * 100) if revenue > 0 else 0
        
        txn_count = self.db.get_transaction_count(start_date, end_date)
        
        return {
            'revenue': round(revenue, 2),
            'expenses': round(expenses, 2),
            'profit': round(profit, 2),
            'profit_margin_percent': round(margin, 2),
            'transaction_count': txn_count,
            'start_date': start_date,
            'end_date': end_date,
            'metric': 'summary'
        }
    
    def get_top_revenue_categories(self, limit: int = 5, 
                                   start_date: Optional[str] = None,
                                   end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get top revenue categories."""
        categories = self.db.get_top_categories('revenue', limit, start_date, end_date)
        
        return {
            'categories': categories,
            'start_date': start_date,
            'end_date': end_date,
            'metric': 'top_revenue_categories'
        }
    
    def get_top_expense_categories(self, limit: int = 5,
                                   start_date: Optional[str] = None,
                                   end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get top expense categories."""
        categories = self.db.get_top_categories('expense', limit, start_date, end_date)
        
        return {
            'categories': categories,
            'start_date': start_date,
            'end_date': end_date,
            'metric': 'top_expense_categories'
        }