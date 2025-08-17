from fastapi import FastAPI, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import asyncio
from utils import extract_pdf_text, groq_extract, clean_groq_data, save_csv

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload_pdf")
async def upload_pdf(file: UploadFile):
    file_path = f"temp_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    text_chunks = extract_pdf_text(file_path)
    raw_data = await groq_extract(text_chunks)  # now async
    cleaned = clean_groq_data(raw_data)
    csv_path = save_csv(cleaned)

    return {"message": "Extraction successful", "data": cleaned, "csv_file": csv_path}
