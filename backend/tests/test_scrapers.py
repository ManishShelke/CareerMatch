"""Scraper adapter unit tests verifying real ATS API schemas and JSON-LD extraction."""

from __future__ import annotations

from app.services.scrapers.ashby import AshbyAdapter
from app.services.scrapers.greenhouse import GreenhouseAdapter
from app.services.scrapers.jsonld import discover_ats_links_in_html, extract_job_postings_from_html
from app.services.scrapers.lever import LeverAdapter


def test_greenhouse_payload_parser():
    adapter = GreenhouseAdapter("examplecorp", "ExampleCorp")
    payload = {
        "jobs": [
            {
                "id": 99100,
                "title": "Backend Engineer",
                "updated_at": "2026-12-01T10:00:00Z",
                "location": {"name": "Bengaluru, India"},
                "absolute_url": "https://boards.greenhouse.io/examplecorp/jobs/99100",
                "content": "&lt;p&gt;We use Python, FastAPI, PostgreSQL and Docker.&lt;/p&gt;",
                "departments": [{"id": 1, "name": "Engineering"}],
                "offices": [{"id": 2, "name": "Bengaluru", "location": "Bengaluru, India"}],
            }
        ],
        "meta": {"total": 1},
    }
    jobs = adapter.parse_payload(payload)
    assert len(jobs) == 1
    j = jobs[0]
    assert j.title == "Backend Engineer"
    assert j.company == "ExampleCorp"
    assert j.location == "Bengaluru, India"
    assert "Python" in j.description
    assert j.source_platform == "greenhouse"
    assert j.department == "Engineering"


def test_lever_us_and_eu_payload_parser():
    adapter = LeverAdapter("eu-company", "EuroTech", region="eu")
    assert adapter.base_url == "https://api.eu.lever.co/v0/postings/eu-company"
    payload = [
        {
            "id": "uuid-123",
            "text": "Full Stack Engineer",
            "categories": {
                "commitment": "Full-time",
                "department": "Product",
                "location": "Remote - Europe",
                "team": "Web",
            },
            "createdAt": 1764500000000,
            "descriptionPlain": "Work with React, TypeScript, and Node.js.",
            "lists": [{"text": "Nice to have", "content": "<li>Kubernetes</li>"}],
            "hostedUrl": "https://jobs.eu.lever.co/eu-company/uuid-123",
            "applyUrl": "https://jobs.eu.lever.co/eu-company/uuid-123/apply",
            "workplaceType": "remote",
            "salaryRange": {"min": 70000, "max": 90000, "currency": "EUR", "interval": "per-year"},
        }
    ]
    jobs = adapter.parse_payload(payload)
    assert len(jobs) == 1
    assert jobs[0].source_platform == "lever_eu"
    assert jobs[0].salary_min == 70000
    assert jobs[0].salary_currency == "EUR"
    assert "Kubernetes" in jobs[0].description


def test_ashby_payload_parser_with_compensation():
    adapter = AshbyAdapter("myboard", "MyBoard")
    payload = {
        "apiVersion": "1",
        "jobs": [
            {
                "id": "ash-1",
                "title": "ML Engineer",
                "location": "San Francisco, CA",
                "department": "AI",
                "isListed": True,
                "isRemote": True,
                "workplaceType": "Remote",
                "descriptionPlain": "Build NLP pipelines using PyTorch and Python.",
                "publishedAt": "2026-12-10T12:00:00Z",
                "employmentType": "FullTime",
                "jobUrl": "https://jobs.ashbyhq.com/myboard/ash-1",
                "applyUrl": "https://jobs.ashbyhq.com/myboard/ash-1/apply",
                "address": {"postalAddress": {"addressCountry": "USA"}},
                "compensation": {
                    "scrapeableCompensationSalarySummary": "$150K - $190K",
                    "compensationTiers": [
                        {
                            "components": [
                                {
                                    "compensationType": "Salary",
                                    "minValue": 150000,
                                    "maxValue": 190000,
                                    "currencyCode": "USD",
                                }
                            ]
                        }
                    ],
                },
            }
        ],
    }
    jobs = adapter.parse_payload(payload)
    assert len(jobs) == 1
    assert jobs[0].salary == "$150K - $190K"
    assert jobs[0].salary_min == 150000.0
    assert jobs[0].country == "USA"
    assert jobs[0].workplace_type == "Remote"


def test_jsonld_extraction_and_ats_link_discovery():
    html = """
    <html>
      <head>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org/",
          "@type": "JobPosting",
          "title": "Python Developer",
          "description": "<p>Build APIs with FastAPI and SQL.</p>",
          "datePosted": "2026-12-05",
          "hiringOrganization": {"@type": "Organization", "name": "TechCo"},
          "jobLocation": {"@type": "Place", "address": {"addressLocality": "Pune", "addressCountry": "India"}},
          "baseSalary": {"@type": "MonetaryAmount", "currency": "INR", "value": {"minValue": 800000, "maxValue": 1400000, "unitText": "YEAR"}},
          "url": "https://techco.example/careers/python-dev"
        }
        </script>
      </head>
      <body>
        <a href="https://boards.greenhouse.io/techco">Greenhouse Board</a>
        <a href="https://jobs.ashbyhq.com/techco-ai">Ashby</a>
      </body>
    </html>
    """
    jobs = extract_job_postings_from_html(html, "https://techco.example/careers")
    assert len(jobs) == 1
    assert jobs[0].title == "Python Developer"
    assert jobs[0].company == "TechCo"
    assert "Pune" in jobs[0].location
    assert jobs[0].salary_min == 800000.0

    links = discover_ats_links_in_html(html, "https://techco.example/careers")
    assert ("greenhouse", "techco") in links
    assert ("ashby", "techco-ai") in links
