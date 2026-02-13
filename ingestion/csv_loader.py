"""
CSV loader that orchestrates schema detection and normalization.
"""
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List
from .schema_detect import SchemaDetector
from .normalize import TransactionNormalizer

class CSVLoader:
    """Loads and processes CSV files into normalized transactions."""
    
    @staticmethod
    def load_csv(file_path: str, filename: str) -> pd.DataFrame:
        """
        Load CSV file with intelligent encoding and delimiter detection.
        """
        try:
            # Try common encodings
            for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    return df
                except UnicodeDecodeError:
                    continue
            
            # If all fail, use default
            return pd.read_csv(file_path)
        except Exception as e:
            raise ValueError(f"Failed to load CSV: {str(e)}")
    
    @staticmethod
    def process_csv(file_path: str, filename: str) -> Dict[str, Any]:
        """
        Process CSV file end-to-end.
        Returns dictionary with transactions and metadata.
        """
        # Load CSV
        df = CSVLoader.load_csv(file_path, filename)
        
        if df.empty:
            return {
                'success': False,
                'error': 'CSV file is empty',
                'transactions': []
            }
        
        # Detect schema
        schema = SchemaDetector.detect_schema(df, filename)
        schema['filename'] = filename
        
        # Validate schema
        is_valid, error_msg = SchemaDetector.validate_schema(schema)
        if not is_valid:
            return {
                'success': False,
                'error': error_msg,
                'transactions': [],
                'schema': schema
            }
        
        # Normalize data
        transactions = TransactionNormalizer.normalize_dataframe(df, schema)
        
        return {
            'success': True,
            'transactions': transactions,
            'schema': schema,
            'total_rows': len(df),
            'processed_rows': len(transactions),
            'transaction_type': schema['transaction_type']
        }