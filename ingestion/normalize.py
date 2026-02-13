"""
Normalize CSV data into canonical transaction format.
Handles revenue calculations and expense normalization.
"""
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from dateutil import parser

class TransactionNormalizer:
    """Normalizes raw CSV data into canonical transaction format."""
    
    @staticmethod
    def clean_amount(value: Any) -> float:
        """
        Clean and convert amount value to float.
        Handles currency symbols, commas, etc.
        """
        if pd.isna(value):
            return 0.0
        
        # Convert to string and clean
        str_val = str(value).strip()
        
        # Remove currency symbols and commas
        str_val = str_val.replace('$', '').replace('£', '').replace('€', '').replace(',', '').strip()
        
        # Handle negative signs
        is_negative = str_val.startswith('-') or str_val.startswith('(')
        str_val = str_val.replace('-', '').replace('(', '').replace(')', '').strip()
        
        try:
            amount = float(str_val)
            return -amount if is_negative else amount
        except:
            return 0.0
    
    @staticmethod
    def parse_date(value: Any) -> str:
        """
        Parse date value and return in YYYY-MM-DD format.
        """
        if pd.isna(value):
            return None
        
        try:
            # Try pandas datetime conversion first
            if isinstance(value, (pd.Timestamp, datetime)):
                return value.strftime('%Y-%m-%d')
            
            # Parse string dates
            parsed = parser.parse(str(value))
            return parsed.strftime('%Y-%m-%d')
        except:
            return None
    
    @staticmethod
    def normalize_revenue_row(row: pd.Series, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize a revenue row.
        Formula: revenue = (guests * per_head) + additional_payments - remaining_amount
        
        If multiple amount columns exist, we try to identify them and calculate revenue.
        Otherwise, we use the primary amount column.
        """
        date_col = schema['date_column']
        amount_cols = schema['amount_columns']
        category_col = schema.get('category_column')
        
        # Parse date
        date = TransactionNormalizer.parse_date(row[date_col])
        if not date:
            return None
        
        # Calculate revenue based on available columns
        revenue = 0.0
        
        # Detect specific revenue calculation columns
        guests_col = None
        per_head_col = None
        additional_col = None
        remaining_col = None
        
        for col in amount_cols:
            col_lower = col.lower()
            if 'guest' in col_lower or 'pax' in col_lower or 'people' in col_lower:
                guests_col = col
            elif 'head' in col_lower or 'rate' in col_lower or 'price' in col_lower:
                per_head_col = col
            elif 'additional' in col_lower or 'extra' in col_lower:
                additional_col = col
            elif 'remaining' in col_lower or 'balance' in col_lower or 'pending' in col_lower:
                remaining_col = col
        
        # Calculate revenue
        if guests_col and per_head_col:
            guests = TransactionNormalizer.clean_amount(row.get(guests_col, 0))
            per_head = TransactionNormalizer.clean_amount(row.get(per_head_col, 0))
            revenue = guests * per_head
        else:
            # Use primary amount column
            revenue = TransactionNormalizer.clean_amount(row[amount_cols[0]])
        
        # Add additional payments if present
        if additional_col:
            revenue += TransactionNormalizer.clean_amount(row.get(additional_col, 0))
        
        # Subtract remaining amount if present
        if remaining_col:
            revenue -= TransactionNormalizer.clean_amount(row.get(remaining_col, 0))
        
        # Ensure revenue is positive
        revenue = abs(revenue)
        
        # Get category
        category = row.get(category_col) if category_col else 'General'
        
        return {
            'date': date,
            'amount': revenue,
            'type': 'revenue',
            'category': str(category) if pd.notna(category) else 'General',
            'source': schema.get('filename', 'unknown')
        }
    
    @staticmethod
    def normalize_expense_row(row: pd.Series, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize an expense row.
        Takes the absolute value of the amount.
        """
        date_col = schema['date_column']
        amount_cols = schema['amount_columns']
        category_col = schema.get('category_column')
        
        # Parse date
        date = TransactionNormalizer.parse_date(row[date_col])
        if not date:
            return None
        
        # Get expense amount (use first amount column)
        amount = TransactionNormalizer.clean_amount(row[amount_cols[0]])
        
        # Ensure expense is positive
        amount = abs(amount)
        
        # Get category
        category = row.get(category_col) if category_col else 'General'
        
        return {
            'date': date,
            'amount': amount,
            'type': 'expense',
            'category': str(category) if pd.notna(category) else 'General',
            'source': schema.get('filename', 'unknown')
        }
    
    @staticmethod
    def normalize_dataframe(df: pd.DataFrame, schema: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Normalize entire DataFrame into list of transaction dictionaries.
        """
        transactions = []
        txn_type = schema['transaction_type']
        
        for idx, row in df.iterrows():
            try:
                if txn_type == 'revenue':
                    txn = TransactionNormalizer.normalize_revenue_row(row, schema)
                else:
                    txn = TransactionNormalizer.normalize_expense_row(row, schema)
                
                if txn and txn['amount'] > 0:  # Only include non-zero transactions
                    transactions.append(txn)
            except Exception as e:
                # Skip rows that fail to normalize
                print(f"Warning: Failed to normalize row {idx}: {e}")
                continue
        
        return transactions