from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import json
# Import the services we created
from .ocr_service import verify_from_image, news_detector

app = FastAPI()

# Allow connections from the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "News Aggregator & Fake News Detector API is running"}

@app.get("/news")
def get_news():
    """Returns the JSON news data fetched by the script."""
    news_path = os.path.join(os.path.dirname(__file__), "../scripts/news_data.json")
    if os.path.exists(news_path):
        with open(news_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    return {"error": "No news data found. Please run scripts/fetch_news.py first."}

@app.post("/verify-ocr")
async def verify_ocr_endpoint(file: UploadFile = File(...)):
    """Receives an image, extracts text, and verifies it."""
    temp_file = f"temp_{file.filename}"
    try:
        with open(temp_file, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Determine verified status using our OCR service
        result = verify_from_image(temp_file)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup
        if os.path.exists(temp_file):
            os.remove(temp_file)

@app.post("/predict")
def predict_news(text: str):
    """Direct text prediction endpoint."""
    return news_detector.predict_article(text)
