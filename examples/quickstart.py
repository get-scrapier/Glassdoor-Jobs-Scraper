"""Glassdoor Jobs Scraper: quickstart.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/quickstart.py
"""
from scrapier_glassdoor_jobs import GlassdoorJobs

client = GlassdoorJobs()  # reads SCRAPIER_API_KEY

for job in client.iter_jobs("data scientist", location="New York",
                            max_items=60):
    print(job["job_title"], job["company_name"],
          job["job_location"]["city"], job["company_size"])
