"""
CSV upload endpoint.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import shutil
from typing import Dict, Any
from ingestion.csv_loader import CSVLoader
from db.storage import DatabaseStorage

router = APIRouter()

# Upload directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

def get_db():
    """Get database instance."""
    return DatabaseStorage()

@router.post("/upload")
async def upload_csv(file: UploadFile = File(...)) -> JSONResponse:
    """
    Upload and process CSV file.
    
    - Saves file to disk
    - Detects schema
    - Normalizes data
    - Inserts into database
    
    Returns processing results and statistics.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    # Save uploaded file
    file_path = UPLOAD_DIR / file.filename
    try:
        with open(file_path, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # Process CSV
    try:
        result = CSVLoader.process_csv(str(file_path), file.filename)
        
        if not result['success']:
            return JSONResponse(
                status_code=400,
                content={
                    'success': False,
                    'error': result['error'],
                    'schema': result.get('schema', {})
                }
            )
        
        # Insert transactions into database
        db = get_db()
        try:
            inserted_count = db.insert_transactions(result['transactions'])
            
            # Get database statistics
            date_range = db.get_date_range()
            total_count = db.get_transaction_count()
            
            return JSONResponse(content={
                'success': True,
                'filename': file.filename,
                'total_rows': result['total_rows'],
                'processed_rows': result['processed_rows'],
                'inserted_rows': inserted_count,
                'transaction_type': result['transaction_type'],
                'schema': {
                    'date_column': result['schema']['date_column'],
                    'amount_columns': result['schema']['amount_columns'],
                    'category_column': result['schema'].get('category_column'),
                },
                'database_stats': {
                    'total_transactions': total_count,
                    'date_range': date_range
                }
            })
        finally:
            db.close()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@router.get("/stats")
async def get_stats() -> Dict[str, Any]:
    """Get database statistics."""
    db = get_db()
    try:
        date_range = db.get_date_range()
        total_count = db.get_transaction_count()
        
        revenue_total = db.get_revenue(
            date_range['earliest'] or '2000-01-01',
            date_range['latest'] or '2099-12-31'
        )
        
        expense_total = db.get_expenses(
            date_range['earliest'] or '2000-01-01',
            date_range['latest'] or '2099-12-31'
        )
        
        return {
            'total_transactions': total_count,
            'date_range': date_range,
            'total_revenue': round(revenue_total, 2),
            'total_expenses': round(expense_total, 2),
            'total_profit': round(revenue_total - expense_total, 2)
        }
    finally:
        db.close()

@router.delete("/data")
async def clear_data() -> Dict[str, str]:
    """Clear all data from database."""
    db = get_db()
    try:
        db.clear_all_data()
        return {'message': 'All data cleared successfully'}
    finally:
        db.close()