---
description: how to run the application
---

To run the FastAPI backend application correctly, follow these steps:

1. **Activate the virtual environment**:
```bash
source .venv/bin/activate
```

2. **Run the application using Uvicorn**:
// turbo
```bash
python -m uvicorn api.main:app --reload --port 8000
```

> [!NOTE]
> Do not run `python api/main.py` directly, as the application uses relative imports which require running the module from the root directory.

Once running, you can access:
- **Frontend**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **API Documentation**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
