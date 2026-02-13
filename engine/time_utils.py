"""
Time utilities for date range calculations and parsing.
"""
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from typing import Tuple, Optional

class TimeUtils:
    """Utilities for working with dates and time periods."""
    
    @staticmethod
    def parse_date(date_str: str) -> datetime:
        """Parse date string to datetime object."""
        try:
            return datetime.strptime(date_str, '%Y-%m-%d')
        except:
            return datetime.now()
    
    @staticmethod
    def format_date(dt: datetime) -> str:
        """Format datetime to YYYY-MM-DD string."""
        return dt.strftime('%Y-%m-%d')
    
    @staticmethod
    def get_today() -> str:
        """Get today's date as YYYY-MM-DD."""
        return TimeUtils.format_date(datetime.now())
    
    @staticmethod
    def get_month_range(year: int, month: int) -> Tuple[str, str]:
        """Get start and end dates for a specific month."""
        start = datetime(year, month, 1)
        
        # Get last day of month
        if month == 12:
            end = datetime(year, 12, 31)
        else:
            end = datetime(year, month + 1, 1) - timedelta(days=1)
        
        return TimeUtils.format_date(start), TimeUtils.format_date(end)
    
    @staticmethod
    def get_last_n_days(n: int) -> Tuple[str, str]:
        """Get date range for last N days including today."""
        end = datetime.now()
        start = end - timedelta(days=n-1)
        return TimeUtils.format_date(start), TimeUtils.format_date(end)
    
    @staticmethod
    def get_last_n_months(n: int) -> Tuple[str, str]:
        """Get date range for last N months."""
        end = datetime.now()
        start = end - relativedelta(months=n)
        return TimeUtils.format_date(start), TimeUtils.format_date(end)
    
    @staticmethod
    def get_year_to_date() -> Tuple[str, str]:
        """Get year-to-date range."""
        end = datetime.now()
        start = datetime(end.year, 1, 1)
        return TimeUtils.format_date(start), TimeUtils.format_date(end)
    
    @staticmethod
    def get_quarter_range(year: int, quarter: int) -> Tuple[str, str]:
        """Get date range for a specific quarter."""
        if quarter == 1:
            start = datetime(year, 1, 1)
            end = datetime(year, 3, 31)
        elif quarter == 2:
            start = datetime(year, 4, 1)
            end = datetime(year, 6, 30)
        elif quarter == 3:
            start = datetime(year, 7, 1)
            end = datetime(year, 9, 30)
        else:  # quarter 4
            start = datetime(year, 10, 1)
            end = datetime(year, 12, 31)
        
        return TimeUtils.format_date(start), TimeUtils.format_date(end)
    
    @staticmethod
    def infer_date_range(period_str: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Infer date range from natural language period description.
        Returns (start_date, end_date) or (None, None) if unable to parse.
        """
        period_lower = period_str.lower().strip()
        
        # Today
        if 'today' in period_lower:
            today = TimeUtils.get_today()
            return today, today
        
        # Yesterday
        if 'yesterday' in period_lower:
            yesterday = TimeUtils.format_date(datetime.now() - timedelta(days=1))
            return yesterday, yesterday
        
        # This week
        if 'this week' in period_lower or 'current week' in period_lower:
            today = datetime.now()
            start = today - timedelta(days=today.weekday())
            return TimeUtils.format_date(start), TimeUtils.get_today()
        
        # Last N days
        if 'last' in period_lower and 'day' in period_lower:
            try:
                n = int(''.join(filter(str.isdigit, period_lower)))
                return TimeUtils.get_last_n_days(n)
            except:
                pass
        
        # Last week
        if 'last week' in period_lower:
            today = datetime.now()
            end = today - timedelta(days=today.weekday() + 1)
            start = end - timedelta(days=6)
            return TimeUtils.format_date(start), TimeUtils.format_date(end)
        
        # This month
        if 'this month' in period_lower or 'current month' in period_lower:
            today = datetime.now()
            return TimeUtils.get_month_range(today.year, today.month)
        
        # Last month
        if 'last month' in period_lower:
            today = datetime.now()
            last_month = today - relativedelta(months=1)
            return TimeUtils.get_month_range(last_month.year, last_month.month)
        
        # Year to date
        if 'year to date' in period_lower or 'ytd' in period_lower:
            return TimeUtils.get_year_to_date()
        
        # This year
        if 'this year' in period_lower or 'current year' in period_lower:
            year = datetime.now().year
            return f"{year}-01-01", TimeUtils.get_today()
        
        # Last year
        if 'last year' in period_lower:
            year = datetime.now().year - 1
            return f"{year}-01-01", f"{year}-12-31"
        
        return None, None