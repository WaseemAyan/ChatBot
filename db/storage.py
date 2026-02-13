"""
Database storage layer using DuckDB for fast analytical queries.
"""
import duckdb
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

class DatabaseStorage:
    def __init__(self, db_path: str = "business_data.duckdb"):
        """Initialize DuckDB connection and create schema."""
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        self._initialize_schema()
    
    def _initialize_schema(self):
        """Create transactions table if it doesn't exist."""
        self.conn.execute("CREATE SEQUENCE IF NOT EXISTS txn_id_seq")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY DEFAULT nextval('txn_id_seq'),
                date DATE NOT NULL,
                amount FLOAT NOT NULL,
                type TEXT NOT NULL,  -- 'revenue' or 'expense'
                category TEXT,
                source TEXT,
                original_file TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better query performance
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_date ON transactions(date)
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_type ON transactions(type)
        """)
    
    def insert_transactions(self, transactions: List[Dict[str, Any]]) -> int:
        """
        Insert multiple transactions into the database.
        Returns the number of rows inserted.
        """
        if not transactions:
            return 0
        
        # Prepare data for batch insert
        values = []
        for txn in transactions:
            values.append((
                txn['date'],
                txn['amount'],
                txn['type'],
                txn.get('category'),
                txn.get('source'),
                txn.get('original_file')
            ))
        
        self.conn.executemany("""
            INSERT INTO transactions (date, amount, type, category, source, original_file)
            VALUES (?, ?, ?, ?, ?, ?)
        """, values)
        
        return len(values)
    
    def query(self, sql: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        """
        Execute a SQL query and return results as list of dicts.
        """
        if params:
            result = self.conn.execute(sql, params).fetchdf()
        else:
            result = self.conn.execute(sql).fetchdf()
        
        return result.to_dict('records')
    
    def get_revenue(self, start_date: str, end_date: str) -> float:
        """Get total revenue for date range."""
        result = self.conn.execute("""
            SELECT COALESCE(SUM(amount), 0) as total
            FROM transactions
            WHERE type = 'revenue'
            AND date >= ?
            AND date <= ?
        """, (start_date, end_date)).fetchone()
        
        return float(result[0]) if result else 0.0
    
    def get_expenses(self, start_date: str, end_date: str) -> float:
        """Get total expenses for date range."""
        result = self.conn.execute("""
            SELECT COALESCE(SUM(amount), 0) as total
            FROM transactions
            WHERE type = 'expense'
            AND date >= ?
            AND date <= ?
        """, (start_date, end_date)).fetchone()
        
        return float(result[0]) if result else 0.0
    
    def get_profit(self, start_date: str, end_date: str) -> float:
        """Calculate profit (revenue - expenses) for date range."""
        revenue = self.get_revenue(start_date, end_date)
        expenses = self.get_expenses(start_date, end_date)
        return revenue - expenses
    
    def get_top_categories(self, txn_type: str, limit: int = 5, 
                          start_date: Optional[str] = None,
                          end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get top categories by amount."""
        sql = """
            SELECT category, SUM(amount) as total
            FROM transactions
            WHERE type = ?
        """
        params = [txn_type]
        
        if start_date:
            sql += " AND date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND date <= ?"
            params.append(end_date)
        
        sql += """
            GROUP BY category
            ORDER BY total DESC
            LIMIT ?
        """
        params.append(limit)
        
        return self.query(sql, tuple(params))
    
    def get_daily_totals(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Get daily revenue and expense totals."""
        result = self.conn.execute("""
            SELECT 
                date,
                SUM(CASE WHEN type = 'revenue' THEN amount ELSE 0 END) as revenue,
                SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expenses,
                SUM(CASE WHEN type = 'revenue' THEN amount ELSE -amount END) as profit
            FROM transactions
            WHERE date >= ? AND date <= ?
            GROUP BY date
            ORDER BY date
        """, (start_date, end_date)).fetchdf()
        
        return result.to_dict('records')
    
    def get_transaction_count(self, start_date: Optional[str] = None,
                             end_date: Optional[str] = None) -> int:
        """Get count of transactions in date range."""
        sql = "SELECT COUNT(*) FROM transactions WHERE 1=1"
        params = []
        
        if start_date:
            sql += " AND date >= ?"
            params.append(start_date)
        if end_date:
            sql += " AND date <= ?"
            params.append(end_date)
        
        result = self.conn.execute(sql, tuple(params) if params else None).fetchone()
        return int(result[0]) if result else 0
    
    def get_date_range(self) -> Dict[str, Optional[str]]:
        """Get the earliest and latest transaction dates."""
        result = self.conn.execute("""
            SELECT MIN(date) as earliest, MAX(date) as latest
            FROM transactions
        """).fetchone()
        
        if result:
            return {
                'earliest': str(result[0]) if result[0] else None,
                'latest': str(result[1]) if result[1] else None
            }
        return {'earliest': None, 'latest': None}
    
    def clear_all_data(self):
        """Clear all transactions (use with caution)."""
        self.conn.execute("DELETE FROM transactions")
    
    def close(self):
        """Close database connection."""
        self.conn.close()