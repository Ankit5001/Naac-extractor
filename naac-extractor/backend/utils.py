import os
import csv
import json
import time
import fitz  # PyMuPDF
import aiohttp
import asyncio
from itertools import cycle
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
GROQ_KEYS = os.getenv("GROQ_API_KEYS")

if not GROQ_KEYS:
    raise ValueError("❌ Missing GROQ_API_KEYS in environment variables or .env file")

API_KEYS = [k.strip() for k in GROQ_KEYS.split(",") if k.strip()]
API_KEY_CYCLE = cycle(API_KEYS)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama3-8b-8192"


# -------------------------------------------------
#  PDF TEXT EXTRACTION
# -------------------------------------------------
def extract_pdf_text(file_path):
    pdf_document = fitz.open(file_path)
    extracted_text = [page.get_text() for page in pdf_document if page.get_text().strip()]
    pdf_document.close()
    return extracted_text


# -------------------------------------------------
#  ASYNC GROQ API EXTRACTION
# -------------------------------------------------
async def fetch_chunk(session, chunk, idx):
    api_key = next(API_KEY_CYCLE)  # rotate keys
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a data extractor. Return only valid JSON, no explanations."},
            {"role": "user", "content": f"Extract structured data from this text:\n\n{chunk}"}
        ],
        "temperature": 0
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    for attempt in range(3):
        try:
            async with session.post(GROQ_API_URL, headers=headers, json=payload) as resp:
                data = await resp.json()

                if "error" in data:
                    if "rate_limit_exceeded" in str(data).lower():
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return None

                raw_output = data["choices"][0]["message"]["content"].strip()
                return json.loads(raw_output)

        except json.JSONDecodeError:
            await asyncio.sleep(2 ** attempt)
        except Exception as e:
            print(f"⚠️ Chunk {idx} error: {e}")
            await asyncio.sleep(2 ** attempt)

    return None


async def groq_extract(chunks):
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_chunk(session, chunk, idx) for idx, chunk in enumerate(chunks)]
        results = await asyncio.gather(*tasks)
    return [r for r in results if r]  # remove None


# -------------------------------------------------
#  CLEANING & CSV SAME AS BEFORE
# -------------------------------------------------
def clean_groq_data(raw_data, na_threshold=0.6):
    """
    Cleans raw Groq data and removes low-quality rows.
    
    - Removes rows with missing authors or title.
    - Removes rows with more than `na_threshold` fraction of NA values.
    """

    cleaned = []
    flat_data = []

    # Flatten nested lists
    for group in raw_data:
        if isinstance(group, list):
            flat_data.extend(group)
        else:
            flat_data.append(group)

    for entry in flat_data:
        authors = entry.get("authors", ["Unknown"]) or ["Unknown"]
        title = entry.get("title", "NA") or "NA"

        # Skip if authors or title is invalid
        if not authors or authors == ["Unknown"] or title == "NA":
            continue

        # Replace missing values with defaults
        cleaned_entry = {
            "authors": authors,
            "title": title,
            "journal": entry.get("journal", "NA") or "NA",
            "volume": entry.get("volume", "NA") or "NA",
            "issue": entry.get("issue", "NA") or "NA",
            "pages": entry.get("pages", "NA") or "NA",
            "month": entry.get("month", "NA") or "NA",
            "year": entry.get("year", "NA") or "NA",
            "indexed": entry.get("indexed", "NA") or "NA",
            "issn": entry.get("issn", ["NA"]) or ["NA"],
            "conference": entry.get("conference", "NA") or "NA",
            "location": entry.get("location", "NA") or "NA"
        }

        # Check % of NA fields
        na_count = sum(1 for v in cleaned_entry.values() if v == "NA" or v == ["NA"])
        na_ratio = na_count / len(cleaned_entry)

        # Skip if too many NAs
        if na_ratio > na_threshold:
            continue

        cleaned.append(cleaned_entry)

    return cleaned



def save_csv(data, filename="output.csv", folder="output"):
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, filename)
    flat_data = []
    if isinstance(data, dict):
        flat_data = [data]
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                flat_data.append(item)
            elif isinstance(item, list):
                flat_data.extend([sub for sub in item if isinstance(sub, dict)])
    else:
        raise TypeError("Unsupported data format for CSV saving")

    for row in flat_data:
        for key, value in row.items():
            if isinstance(value, list):
                row[key] = ", ".join(map(str, value))

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=flat_data[0].keys())
        writer.writeheader()
        writer.writerows(flat_data)

    return filepath
