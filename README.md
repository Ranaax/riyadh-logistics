# Riyadh Micro-Fulfillment Site Selection — Prototype

Working prototype for the Infinite PL Data & AI GDP case study.
See `logistics_ai_solution.md` (in the main deliverables) for the full
problem/solution writeup — this README is just for running the code.

Project folder (your machine):
`C:\Users\ranaa\OneDrive\Desktop\riyadh_logistics`

## What it does
- **Map tab:** scores 17 Riyadh districts on a "logistics gap score"
  (demand weight × distance to nearest known logistics cluster) and plots
  them against real supply-cluster locations (SILZ, MODON industrial cities,
  Sudair, Highway 40 corridor).
- **Advisor Chat tab:** a RAG-grounded agent that answers questions using
  only retrieved source snippets (GASTAT/TGA/Knight Frank data), and calls
  a live scoring tool when asked to evaluate a specific candidate site.

## Run locally (Windows)
Open PowerShell or Command Prompt:
```
cd C:\Users\ranaa\OneDrive\Desktop\riyadh_logistics
pip install -r requirements.txt
copy .env.example .env
```
Then open `.env` and paste your real key in place of `your_key_here`.
`.env` is listed in `.gitignore`, so it never gets pushed to GitHub even if
you push this whole folder.
```
python app.py
```
(Alternative without `.env`: `set GEMINI_API_KEY=your_key_here` before running,
or `$env:GEMINI_API_KEY="your_key_here"` in PowerShell.)

Then open the local URL Gradio prints (default http://0.0.0.0:7860).

## Getting a Gemini API key (free)
1. Go to https://aistudio.google.com/apikey
2. Sign in with a Google account and create a key
3. Gemini has a free tier, so no billing setup needed for a prototype this size

## About the API key
The Map tab and the retrieval pipeline work with **no API key** — try
`python agent.py` or `python gap_score.py` directly to see this.
Setting `GEMINI_API_KEY` upgrades the Advisor Chat tab from a raw
retrieval printout into a natural-language answer with live tool-calling
(model: `gemini-2.5-flash`). This is the recommended way to demo it,
but the underlying pipeline is inspectable either way.

## File guide
- `data/riyadh_geo.py` — district demand points + known logistics supply
  clusters (coordinates are prototype-accuracy; see in-file note)
- `gap_score.py` — deterministic scoring engine, pure Python + pandas
  (no geopandas/shapely — avoids native GDAL install issues on Windows)
- `rag_store.py` — the 9 source snippets used in the data story + a
  pure-Python TF-IDF retriever (no scikit-learn/scipy — avoids native
  build issues on Windows)
- `agent.py` — RAG + tool-use orchestration (Gemini, automatic function calling)
- `app.py` — Gradio UI tying it together

## Known limitations (for the video walkthrough)
- District demand weights are a reasoned proxy, not official per-district
  order data (which isn't publicly broken down below regional level).
- Cluster coordinates are city-district-accuracy, not surveyed parcel
  coordinates.
- These are the two items flagged in the "Still Needed" checklist of
  `logistics_ai_solution.md` — worth stating openly rather than presenting
  the prototype as more precise than it is.
