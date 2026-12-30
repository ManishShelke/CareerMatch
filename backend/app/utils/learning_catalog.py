"""Verified official documentation resources and practical project templates.

Never includes invented paid courses or fake certification providers.
"""

from __future__ import annotations

from typing import Dict, List

OFFICIAL_DOCS_CATALOG: Dict[str, Dict[str, str]] = {
    "Python": {"title": "Python Official Documentation", "url": "https://docs.python.org/3/", "type": "official_docs"},
    "TypeScript": {"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/", "type": "official_docs"},
    "JavaScript": {"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "type": "official_docs"},
    "React": {"title": "React Official Docs", "url": "https://react.dev/learn", "type": "official_docs"},
    "Next.js": {"title": "Next.js App Router Docs", "url": "https://nextjs.org/docs", "type": "official_docs"},
    "FastAPI": {"title": "FastAPI Official Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "official_docs"},
    "Django": {"title": "Django Documentation", "url": "https://docs.djangoproject.com/", "type": "official_docs"},
    "Flask": {"title": "Flask Documentation", "url": "https://flask.palletsprojects.com/", "type": "official_docs"},
    "Node.js": {"title": "Node.js Learn Docs", "url": "https://nodejs.org/en/learn", "type": "official_docs"},
    "PostgreSQL": {"title": "PostgreSQL Official Docs", "url": "https://www.postgresql.org/docs/current/", "type": "official_docs"},
    "MySQL": {"title": "MySQL Reference Manual", "url": "https://dev.mysql.com/doc/", "type": "official_docs"},
    "MongoDB": {"title": "MongoDB Documentation", "url": "https://www.mongodb.com/docs/", "type": "official_docs"},
    "Redis": {"title": "Redis Documentation", "url": "https://redis.io/docs/latest/", "type": "official_docs"},
    "SQL": {"title": "PostgreSQL SQL Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial-sql.html", "type": "official_docs"},
    "Docker": {"title": "Docker Official Docs", "url": "https://docs.docker.com/get-started/", "type": "official_docs"},
    "Kubernetes": {"title": "Kubernetes Documentation", "url": "https://kubernetes.io/docs/home/", "type": "official_docs"},
    "Terraform": {"title": "Terraform Documentation", "url": "https://developer.hashicorp.com/terraform/docs", "type": "official_docs"},
    "AWS": {"title": "AWS Documentation", "url": "https://docs.aws.amazon.com/", "type": "official_docs"},
    "GCP": {"title": "Google Cloud Documentation", "url": "https://cloud.google.com/docs", "type": "official_docs"},
    "Azure": {"title": "Microsoft Azure Docs", "url": "https://learn.microsoft.com/en-us/azure/", "type": "official_docs"},
    "Git": {"title": "Pro Git Book (Official)", "url": "https://git-scm.com/book/en/v2", "type": "official_docs"},
    "GitHub Actions": {"title": "GitHub Actions Docs", "url": "https://docs.github.com/en/actions", "type": "official_docs"},
    "CI/CD": {"title": "GitHub Actions CI/CD Guides", "url": "https://docs.github.com/en/actions/guides", "type": "guide"},
    "Linux": {"title": "The Linux Command Line & Docs", "url": "https://www.kernel.org/doc/html/latest/", "type": "official_docs"},
    "PyTorch": {"title": "PyTorch Tutorials", "url": "https://pytorch.org/tutorials/", "type": "official_docs"},
    "TensorFlow": {"title": "TensorFlow Guide", "url": "https://www.tensorflow.org/guide", "type": "official_docs"},
    "scikit-learn": {"title": "scikit-learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "type": "official_docs"},
    "spaCy": {"title": "spaCy Documentation", "url": "https://spacy.io/usage", "type": "official_docs"},
    "Hugging Face": {"title": "Hugging Face Transformers Docs", "url": "https://huggingface.co/docs/transformers/", "type": "official_docs"},
    "LangChain": {"title": "LangChain Documentation", "url": "https://python.langchain.com/docs/", "type": "official_docs"},
    "pandas": {"title": "pandas User Guide", "url": "https://pandas.pydata.org/docs/user_guide/", "type": "official_docs"},
    "NumPy": {"title": "NumPy Documentation", "url": "https://numpy.org/doc/stable/", "type": "official_docs"},
    "GraphQL": {"title": "GraphQL Official Learn", "url": "https://graphql.org/learn/", "type": "official_docs"},
    "Pytest": {"title": "pytest Documentation", "url": "https://docs.pytest.org/en/stable/", "type": "official_docs"},
    "Playwright": {"title": "Playwright Documentation", "url": "https://playwright.dev/docs/intro", "type": "official_docs"},
    "Go": {"title": "Go Official Documentation", "url": "https://go.dev/doc/", "type": "official_docs"},
    "Rust": {"title": "The Rust Programming Language Book", "url": "https://doc.rust-lang.org/book/", "type": "official_docs"},
    "Java": {"title": "Oracle Java Documentation", "url": "https://docs.oracle.com/en/java/", "type": "official_docs"},
    "Spring Boot": {"title": "Spring Boot Reference Docs", "url": "https://docs.spring.io/spring-boot/", "type": "official_docs"},
    "Tailwind CSS": {"title": "Tailwind CSS Docs", "url": "https://tailwindcss.com/docs", "type": "official_docs"},
    "Apache Kafka": {"title": "Apache Kafka Documentation", "url": "https://kafka.apache.org/documentation/", "type": "official_docs"},
    "Airflow": {"title": "Apache Airflow Docs", "url": "https://airflow.apache.org/docs/", "type": "official_docs"},
    "SQLAlchemy": {"title": "SQLAlchemy 2.0 Docs", "url": "https://docs.sqlalchemy.org/en/20/", "type": "official_docs"},
    "System Design": {"title": "AWS Well-Architected Framework", "url": "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html", "type": "guide"},
    "Machine Learning": {"title": "Google Machine Learning Crash Course", "url": "https://developers.google.com/machine-learning/crash-course", "type": "guide"},
    "NLP": {"title": "Hugging Face NLP Course", "url": "https://huggingface.co/learn/nlp-course/", "type": "guide"},
    "LLMs": {"title": "Hugging Face LLM & Transformers Docs", "url": "https://huggingface.co/docs/transformers/llm_tutorial", "type": "guide"},
    "REST APIs": {"title": "MDN HTTP & REST Overview", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP", "type": "guide"},
    "Kubernetes": {"title": "Kubernetes Documentation", "url": "https://kubernetes.io/docs/home/", "type": "official_docs"},
}

# Only well-known, real industry certifications tied directly to skills
REAL_CERTIFICATIONS_BY_SKILL: Dict[str, str] = {
    "AWS": "AWS Certified Cloud Practitioner or AWS Certified Solutions Architect – Associate",
    "GCP": "Google Cloud Associate Cloud Engineer",
    "Azure": "Microsoft Certified: Azure Fundamentals (AZ-900) or Azure Developer Associate (AZ-204)",
    "Kubernetes": "Certified Kubernetes Application Developer (CKAD) or CKA",
    "Terraform": "HashiCorp Certified: Terraform Associate",
    "PostgreSQL": "Check vendor-neutral SQL practice; PostgreSQL does not mandate a single official certification",
    "Docker": "Docker Foundations (focus on hands-on containerized deployments)",
}


def get_resources_for_skills(skills: List[str], limit: int = 12) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    seen_urls = set()
    for skill in skills:
        entry = OFFICIAL_DOCS_CATALOG.get(skill)
        if entry and entry["url"] not in seen_urls:
            seen_urls.add(entry["url"])
            items.append({**entry, "skill": skill, "verified": True})
        if len(items) >= limit:
            break
    return items


def get_certifications_for_skills(skills: List[str], limit: int = 5) -> List[str]:
    certs: List[str] = []
    for skill in skills:
        if skill in REAL_CERTIFICATIONS_BY_SKILL:
            label = f"{skill}: {REAL_CERTIFICATIONS_BY_SKILL[skill]}"
            if label not in certs:
                certs.append(label)
        if len(certs) >= limit:
            break
    return certs
