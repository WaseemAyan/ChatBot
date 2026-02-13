"""
Query filters for refining metrics calculations.
"""
from typing import List, Optional, Dict, Any

class QueryFilter:
    """Represents a filter to apply to metrics queries."""
    
    def __init__(self, field: str, operator: str, value: Any):
        self.field = field
        self.operator = operator
        self.value = value
    
    def to_sql_condition(self) -> tuple[str, Any]:
        """Convert filter to SQL WHERE condition."""
        if self.operator == 'equals':
            return f"{self.field} = ?", self.value
        elif self.operator == 'not_equals':
            return f"{self.field} != ?", self.value
        elif self.operator == 'contains':
            return f"{self.field} LIKE ?", f"%{self.value}%"
        elif self.operator == 'greater_than':
            return f"{self.field} > ?", self.value
        elif self.operator == 'less_than':
            return f"{self.field} < ?", self.value
        else:
            return "1=1", None

class FilterBuilder:
    """Builds SQL filters from filter specifications."""
    
    @staticmethod
    def build_filters(filters: List[Dict[str, Any]]) -> tuple[str, List[Any]]:
        """
        Build SQL WHERE clause from list of filter dicts.
        Returns (sql_condition, params).
        """
        if not filters:
            return "1=1", []
        
        conditions = []
        params = []
        
        for f in filters:
            query_filter = QueryFilter(
                field=f.get('field', 'category'),
                operator=f.get('operator', 'equals'),
                value=f.get('value')
            )
            
            condition, param = query_filter.to_sql_condition()
            conditions.append(condition)
            if param is not None:
                params.append(param)
        
        sql = " AND ".join(conditions)
        return sql, params