from fastapi import FastAPI, Query
from jobspy import scrape_jobs
import pandas as pd

app = FastAPI(title="JobSpy Wrapper")


def clean(value):
    """NaN/NaT zu None machen, damit das JSON gueltig ist."""
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/jobs")
def get_jobs(
    search: str = Query("Frontend Developer", description="Suchbegriff"),
    location: str = Query("Kassel, Germany", description="Ort, Land"),
    sites: str = Query("indeed,google,linkedin", description="Quellen, kommagetrennt"),
    results: int = Query(20, ge=1, le=100, description="Ergebnisse pro Quelle"),
    hours_old: int = Query(168, ge=1, description="Nur Jobs der letzten X Stunden"),
):
    site_list = [s.strip() for s in sites.split(",") if s.strip()]

    try:
        df = scrape_jobs(
            site_name=site_list,
            search_term=search,
            # Google Jobs braucht einen eigenen, natuersprachlichen Suchbegriff:
            google_search_term=f"{search} Jobs in {location}",
            location=location,
            results_wanted=results,
            hours_old=hours_old,
            country_indeed="Germany",
        )
    except Exception as e:
        # Wenn das Scraping scheitert, lieber leer zurueck als crashen
        return {"error": str(e), "anzahl": 0, "jobs": []}

    if df is None or df.empty:
        return {"anzahl": 0, "jobs": []}

    jobs = []
    for _, row in df.iterrows():
        beschreibung = clean(row.get("description"))
        if beschreibung:
            # Beschreibung kappen, damit der spaetere AI-Prompt nicht explodiert
            beschreibung = str(beschreibung)[:1500]

        jobs.append({
            "titel": clean(row.get("title")),
            "firma": clean(row.get("company")),
            "ort": clean(row.get("location")),
            "link": clean(row.get("job_url")),
            "beschreibung": beschreibung,
            "quelle": clean(row.get("site")),
        })

    return {"anzahl": len(jobs), "jobs": jobs}
