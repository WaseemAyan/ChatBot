"""
Schema detection for CSV files.
Auto-detects date and amount columns using heuristics.
"""
import pandas as pd
import re
from typing import Dict, Optional, List
from dateutil import parser

class SchemaDetector:
    """Detects schema from CSV files using column name heuristics and data analysis."""
    
    # Keywords for different column types
    DATE_KEYWORDS = ['date', 'day', 'time', 'created', 'timestamp', 'when']
    AMOUNT_KEYWORDS = ['amount', 'price', 'cost', 'total', 'value', 'sum', 'revenue', 'expense', 'payment']
    CATEGORY_KEYWORDS = ['category', 'type', 'class', 'group', 'department']
    
    # Revenue-specific keywords
    REVENUE_KEYWORDS = ['revenue', 'income', 'sales', 'booking', 'guest', 'customer', 'payment', 'received']
    
    # Expense-specific keywords
    EXPENSE_KEYWORDS = ['expense', 'cost', 'spent', 'payment', 'vendor', 'supplier', 'bill']
    
    @staticmethod
    def normalize_column_name(col: str) -> str:
        """Normalize column name for matching."""
        return col.lower().strip().replace(' ', '_').replace('-', '_')
    
    @staticmethod
    def detect_date_column(df: pd.DataFrame) -> Optional[str]:
        """
        Detect the date column by checking column names and data types.
        Returns the original column name.
        """
        for col in df.columns:
            norm_col = SchemaDetector.normalize_column_name(col)
            
            # Check column name
            if any(keyword in norm_col for keyword in SchemaDetector.DATE_KEYWORDS):
                return col
            
            # Check if column contains date-like values
            try:
                sample = df[col].dropna().head(10)
                if len(sample) > 0:
                    # Try parsing first few values
                    parsed_count = 0
                    for val in sample:
                        try:
                            parser.parse(str(val))
                            parsed_count += 1
                        except:
                            pass
                    
                    # If most values parse as dates, it's likely a date column
                    if parsed_count >= len(sample) * 0.7:
                        return col
            except:
                pass
        
        return None
    
    @staticmethod
    def detect_amount_columns(df: pd.DataFrame) -> List[str]:
        """
        Detect amount columns (can be multiple).
        Returns list of column names that contain numeric amounts.
        """
        amount_cols = []
        
        for col in df.columns:
            norm_col = SchemaDetector.normalize_column_name(col)
            
            # Check column name
            if any(keyword in norm_col for keyword in SchemaDetector.AMOUNT_KEYWORDS):
                # Verify it contains numeric data
                try:
                    if pd.api.types.is_numeric_dtype(df[col]) or \
                       df[col].dropna().apply(lambda x: str(x).replace(',', '').replace('$', '').replace('-', '').replace('.', '', 1).isdigit()).mean() > 0.7:
                        amount_cols.append(col)
                except:
                    pass
        
        return amount_cols
    
    @staticmethod
    def detect_category_column(df: pd.DataFrame) -> Optional[str]:
        """Detect category/type column."""
        for col in df.columns:
            norm_col = SchemaDetector.normalize_column_name(col)
            
            if any(keyword in norm_col for keyword in SchemaDetector.CATEGORY_KEYWORDS):
                return col
        
        return None
    
    @staticmethod
    def infer_transaction_type(filename: str, df: pd.DataFrame) -> str:
        """
        Infer if this CSV contains revenue or expense data.
        Based on filename and column names.
        """
        filename_lower = filename.lower()
        
        # Check filename first
        if any(keyword in filename_lower for keyword in SchemaDetector.REVENUE_KEYWORDS):
            return 'revenue'
        if any(keyword in filename_lower for keyword in SchemaDetector.EXPENSE_KEYWORDS):
            return 'expense'
        
        # Check column names
        columns_str = ' '.join([col.lower() for col in df.columns])
        
        revenue_score = sum(1 for keyword in SchemaDetector.REVENUE_KEYWORDS if keyword in columns_str)
        expense_score = sum(1 for keyword in SchemaDetector.EXPENSE_KEYWORDS if keyword in columns_str)
        
        if revenue_score > expense_score:
            return 'revenue'
        elif expense_score > revenue_score:
            return 'expense'
        
        # Default to expense if unclear
        return 'expense'
    
    @staticmethod
    def detect_schema(df: pd.DataFrame, filename: str) -> Dict[str, any]:
        """
        Detect complete schema from DataFrame.
        Returns a dictionary with detected columns and transaction type.
        """
        date_col = SchemaDetector.detect_date_column(df)
        amount_cols = SchemaDetector.detect_amount_columns(df)
        category_col = SchemaDetector.detect_category_column(df)
        txn_type = SchemaDetector.infer_transaction_type(filename, df)
        
        return {
            'date_column': date_col,
            'amount_columns': amount_cols,
            'category_column': category_col,
            'transaction_type': txn_type,
            'all_columns': list(df.columns)
        }
    
    @staticmethod
    def validate_schema(schema: Dict[str, any]) -> tuple[bool, str]:
        """
        Validate that required fields are detected.
        Returns (is_valid, error_message).
        """
        if not schema.get('date_column'):
            return False, "Could not detect date column. Please ensure your CSV has a date column."
        
        if not schema.get('amount_columns') or len(schema['amount_columns']) == 0:
            return False, "Could not detect amount column. Please ensure your CSV has numeric amount columns."
        
        return True, ""