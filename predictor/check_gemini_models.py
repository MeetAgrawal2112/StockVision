
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

# Script is in <project_root>/predictor/
# .env is in <project_root>/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

print("Project root:", PROJECT_ROOT)
print(".env path:", ENV_PATH)
print(".env exists:", ENV_PATH.exists())

load_dotenv(ENV_PATH, override=True)

key = os.getenv("GEMINI_API_KEY", "").strip()

if not key:
    raise RuntimeError(
        f"GEMINI_API_KEY was not loaded. Check this file: {ENV_PATH}"
    )

print("GEMINI_API_KEY loaded:", True)

response = requests.get(
    "https://generativelanguage.googleapis.com/v1beta/models",
    headers={"x-goog-api-key": key},
    timeout=20,
)

print("HTTP status:", response.status_code)

if response.status_code != 200:
    print("API error:", response.text[:1500])
    response.raise_for_status()

models = response.json().get("models", [])
available = []

for model in models:
    methods = model.get("supportedGenerationMethods", [])
    if "generateContent" in methods:
        name = model["name"]
        available.append(name)
        print(name)

if not available:
    print("No models supporting generateContent were returned.")
