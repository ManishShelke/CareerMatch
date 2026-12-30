"""Curated skill taxonomy, alias mapping, and deterministic boundary-safe extractor."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

# Mapping: canonical skill name -> (category, list of regex-safe aliases/synonyms)
SKILL_TAXONOMY: Dict[str, Tuple[str, List[str]]] = {
    # Programming Languages
    "Python": ("Programming Languages", ["python", "python3"]),
    "JavaScript": ("Programming Languages", ["javascript", "js", "ecmascript", "es6"]),
    "TypeScript": ("Programming Languages", ["typescript", "ts"]),
    "Java": ("Programming Languages", ["java"]),
    "C++": ("Programming Languages", ["c++", "cpp"]),
    "C#": ("Programming Languages", ["c#", "csharp", "c-sharp"]),
    "C": ("Programming Languages", ["c language", "ansi c"]),
    "Go": ("Programming Languages", ["golang", "go language"]),
    "Rust": ("Programming Languages", ["rust"]),
    "Kotlin": ("Programming Languages", ["kotlin"]),
    "Swift": ("Programming Languages", ["swift"]),
    "PHP": ("Programming Languages", ["php"]),
    "Ruby": ("Programming Languages", ["ruby"]),
    "Scala": ("Programming Languages", ["scala"]),
    "R": ("Programming Languages", ["r programming", "r language", "rstudio"]),
    "SQL": ("Programming Languages", ["sql"]),
    "Bash": ("Programming Languages", ["bash", "shell scripting", "shell script", "sh"]),
    "HTML": ("Programming Languages", ["html", "html5"]),
    "CSS": ("Programming Languages", ["css", "css3", "scss", "sass"]),
    "Dart": ("Programming Languages", ["dart"]),

    # Frameworks & Libraries
    "React": ("Frameworks", ["react", "reactjs", "react.js"]),
    "Next.js": ("Frameworks", ["next.js", "nextjs"]),
    "Vue.js": ("Frameworks", ["vue", "vue.js", "vuejs"]),
    "Angular": ("Frameworks", ["angular", "angularjs"]),
    "Svelte": ("Frameworks", ["svelte", "sveltekit"]),
    "Node.js": ("Frameworks", ["node.js", "nodejs"]),
    "Express.js": ("Frameworks", ["express.js", "expressjs", "express"]),
    "NestJS": ("Frameworks", ["nestjs", "nest.js"]),
    "FastAPI": ("Frameworks", ["fastapi", "fast api"]),
    "Django": ("Frameworks", ["django"]),
    "Flask": ("Frameworks", ["flask"]),
    "Spring Boot": ("Frameworks", ["spring boot", "springboot", "spring framework"]),
    "ASP.NET": ("Frameworks", ["asp.net", "dotnet", ".net", ".net core"]),
    "Ruby on Rails": ("Frameworks", ["ruby on rails", "rails"]),
    "Laravel": ("Frameworks", ["laravel"]),
    "React Native": ("Frameworks", ["react native"]),
    "Flutter": ("Frameworks", ["flutter"]),
    "Tailwind CSS": ("Frameworks", ["tailwind", "tailwindcss", "tailwind css"]),
    "Bootstrap": ("Frameworks", ["bootstrap"]),
    "Redux": ("Frameworks", ["redux", "redux toolkit"]),
    "GraphQL": ("Frameworks", ["graphql"]),
    "REST APIs": ("Frameworks", ["rest api", "rest apis", "restful", "restful apis", "rest"]),
    "gRPC": ("Frameworks", ["grpc"]),
    "SQLAlchemy": ("Frameworks", ["sqlalchemy"]),
    "Prisma": ("Frameworks", ["prisma"]),
    "Hibernate": ("Frameworks", ["hibernate"]),
    "Fastify": ("Frameworks", ["fastify"]),
    "Framer Motion": ("Frameworks", ["framer motion"]),

    # Databases
    "PostgreSQL": ("Databases", ["postgresql", "postgres", "psql"]),
    "MySQL": ("Databases", ["mysql"]),
    "SQLite": ("Databases", ["sqlite", "sqlite3"]),
    "MongoDB": ("Databases", ["mongodb", "mongo"]),
    "Redis": ("Databases", ["redis"]),
    "Elasticsearch": ("Databases", ["elasticsearch", "elastic search"]),
    "DynamoDB": ("Databases", ["dynamodb", "dynamo db"]),
    "Cassandra": ("Databases", ["cassandra"]),
    "Oracle DB": ("Databases", ["oracle db", "oracle database", "pl/sql"]),
    "SQL Server": ("Databases", ["sql server", "mssql", "ms sql"]),
    "Firebase": ("Databases", ["firebase", "firestore"]),
    "Supabase": ("Databases", ["supabase"]),
    "Neo4j": ("Databases", ["neo4j"]),
    "pgvector": ("Databases", ["pgvector"]),
    "Pinecone": ("Databases", ["pinecone"]),
    "ChromaDB": ("Databases", ["chromadb", "chroma"]),
    "BigQuery": ("Databases", ["bigquery", "big query"]),
    "Snowflake": ("Databases", ["snowflake"]),

    # Cloud & DevOps
    "AWS": ("Cloud & DevOps", ["aws", "amazon web services"]),
    "Azure": ("Cloud & DevOps", ["azure", "microsoft azure"]),
    "GCP": ("Cloud & DevOps", ["gcp", "google cloud", "google cloud platform"]),
    "Docker": ("Cloud & DevOps", ["docker", "containerization", "containers"]),
    "Kubernetes": ("Cloud & DevOps", ["kubernetes", "k8s"]),
    "Terraform": ("Cloud & DevOps", ["terraform", "iac"]),
    "Ansible": ("Cloud & DevOps", ["ansible"]),
    "Jenkins": ("Cloud & DevOps", ["jenkins"]),
    "GitHub Actions": ("Cloud & DevOps", ["github actions"]),
    "GitLab CI": ("Cloud & DevOps", ["gitlab ci", "gitlab ci/cd"]),
    "CI/CD": ("Cloud & DevOps", ["ci/cd", "cicd", "continuous integration", "continuous deployment"]),
    "Nginx": ("Cloud & DevOps", ["nginx"]),
    "Linux": ("Cloud & DevOps", ["linux", "ubuntu", "debian", "unix"]),
    "Git": ("Cloud & DevOps", ["git", "github", "gitlab", "bitbucket"]),
    "Prometheus": ("Cloud & DevOps", ["prometheus"]),
    "Grafana": ("Cloud & DevOps", ["grafana"]),
    "Datadog": ("Cloud & DevOps", ["datadog"]),
    "Cloudflare": ("Cloud & DevOps", ["cloudflare", "cloudflare workers"]),
    "Vercel": ("Cloud & DevOps", ["vercel"]),
    "Apache Kafka": ("Cloud & DevOps", ["kafka", "apache kafka"]),
    "RabbitMQ": ("Cloud & DevOps", ["rabbitmq"]),
    "Airflow": ("Cloud & DevOps", ["airflow", "apache airflow"]),
    "Apache Spark": ("Cloud & DevOps", ["spark", "apache spark", "pyspark"]),
    "dbt": ("Cloud & DevOps", ["dbt"]),
    "Microservices": ("Cloud & DevOps", ["microservices", "microservice architecture"]),
    "Serverless": ("Cloud & DevOps", ["serverless", "aws lambda", "lambda"]),

    # AI, ML & Data Science
    "Machine Learning": ("AI & ML", ["machine learning", "ml"]),
    "Deep Learning": ("AI & ML", ["deep learning", "neural networks"]),
    "NLP": ("AI & ML", ["nlp", "natural language processing"]),
    "LLMs": ("AI & ML", ["llm", "llms", "large language model", "large language models", "generative ai", "genai"]),
    "RAG": ("AI & ML", ["rag", "retrieval augmented generation", "retrieval-augmented generation"]),
    "PyTorch": ("AI & ML", ["pytorch"]),
    "TensorFlow": ("AI & ML", ["tensorflow"]),
    "Keras": ("AI & ML", ["keras"]),
    "scikit-learn": ("AI & ML", ["scikit-learn", "sklearn", "scikit learn"]),
    "spaCy": ("AI & ML", ["spacy"]),
    "Hugging Face": ("AI & ML", ["hugging face", "huggingface", "transformers"]),
    "Sentence Transformers": ("AI & ML", ["sentence transformers", "sentence-transformers"]),
    "LangChain": ("AI & ML", ["langchain"]),
    "LangGraph": ("AI & ML", ["langgraph"]),
    "OpenCV": ("AI & ML", ["opencv"]),
    "Computer Vision": ("AI & ML", ["computer vision"]),
    "pandas": ("AI & ML", ["pandas"]),
    "NumPy": ("AI & ML", ["numpy"]),
    "SciPy": ("AI & ML", ["scipy"]),
    "Matplotlib": ("AI & ML", ["matplotlib", "seaborn"]),
    "Power BI": ("AI & ML", ["power bi", "powerbi"]),
    "Tableau": ("AI & ML", ["tableau"]),
    "Excel": ("AI & ML", ["microsoft excel", "excel"]),
    "MLflow": ("AI & ML", ["mlflow"]),
    "Feature Engineering": ("AI & ML", ["feature engineering"]),
    "Prompt Engineering": ("AI & ML", ["prompt engineering"]),
    "Fine-tuning": ("AI & ML", ["fine-tuning", "finetuning", "lora", "qlora"]),
    "Statistics": ("AI & ML", ["statistics", "statistical modeling", "a/b testing"]),
    "Data Analysis": ("AI & ML", ["data analysis", "data analytics"]),
    "ETL": ("AI & ML", ["etl", "elt", "data pipelines", "data pipeline"]),

    # Testing, Security & Tools
    "Pytest": ("Testing & Tools", ["pytest"]),
    "Jest": ("Testing & Tools", ["jest"]),
    "Playwright": ("Testing & Tools", ["playwright"]),
    "Cypress": ("Testing & Tools", ["cypress"]),
    "Selenium": ("Testing & Tools", ["selenium"]),
    "Unit Testing": ("Testing & Tools", ["unit testing", "unit tests", "tdd"]),
    "Postman": ("Testing & Tools", ["postman"]),
    "Figma": ("Testing & Tools", ["figma"]),
    "Jira": ("Testing & Tools", ["jira"]),
    "OAuth 2.0": ("Testing & Tools", ["oauth", "oauth2", "oauth 2.0"]),
    "JWT": ("Testing & Tools", ["jwt", "json web token"]),
    "WebSockets": ("Testing & Tools", ["websocket", "websockets"]),
    "System Design": ("Testing & Tools", ["system design", "distributed systems"]),
    "Data Structures & Algorithms": ("Testing & Tools", ["data structures", "algorithms", "dsa"]),
    "Object-Oriented Programming": ("Testing & Tools", ["oop", "object-oriented", "object oriented"]),
    "Web Scraping": ("Testing & Tools", ["web scraping", "beautifulsoup", "scrapy"]),
    "Cybersecurity": ("Testing & Tools", ["cybersecurity", "owasp", "appsec", "security engineering"]),
    "Agile / Scrum": ("Testing & Tools", ["agile", "scrum", "kanban"]),

    # Soft Skills
    "Communication": ("Soft Skills", ["communication", "written communication", "verbal communication"]),
    "Leadership": ("Soft Skills", ["leadership", "team leadership", "mentoring", "mentorship"]),
    "Problem Solving": ("Soft Skills", ["problem solving", "problem-solving", "analytical thinking"]),
    "Collaboration": ("Soft Skills", ["collaboration", "cross-functional", "teamwork", "team player"]),
    "Time Management": ("Soft Skills", ["time management", "prioritization"]),
    "Adaptability": ("Soft Skills", ["adaptability", "fast learner", "self-starter"]),
    "Stakeholder Management": ("Soft Skills", ["stakeholder management", "stakeholder communication"]),
    "Project Management": ("Soft Skills", ["project management", "ownership"]),
    "Critical Thinking": ("Soft Skills", ["critical thinking"]),
}

# Compile regexes once for fast, boundary-safe matching
_COMPILED_PATTERNS: List[Tuple[str, str, List[re.Pattern[str]]]] = []


def _compile_alias(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias)
    # Use custom boundary rules so symbols like C++, C#, .NET, Node.js match cleanly
    return re.compile(rf"(?<![a-zA-Z0-9_]){escaped}(?![a-zA-Z0-9_])", re.IGNORECASE)


for _canon, (_cat, _aliases) in SKILL_TAXONOMY.items():
    _COMPILED_PATTERNS.append((_canon, _cat, [_compile_alias(a) for a in _aliases]))

# Build lowercase canonical lookup
CANONICAL_BY_LOWER: Dict[str, Tuple[str, str]] = {}
for _canon, (_cat, _aliases) in SKILL_TAXONOMY.items():
    CANONICAL_BY_LOWER[_canon.lower()] = (_canon, _cat)
    for _a in _aliases:
        CANONICAL_BY_LOWER[_a.lower()] = (_canon, _cat)


def extract_skills_with_evidence(text: str) -> List[Dict[str, str]]:
    """Extract canonical skills present in text along with short evidence snippets."""
    if not text:
        return []
    found: List[Dict[str, str]] = []
    seen = set()
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for canon, category, patterns in _COMPILED_PATTERNS:
        if canon in seen:
            continue
        matched = False
        evidence_line = ""
        for pat in patterns:
            if pat.search(text):
                matched = True
                for line in lines:
                    if pat.search(line):
                        evidence_line = line[:180]
                        break
                break
        if matched:
            seen.add(canon)
            found.append(
                {
                    "name": canon,
                    "category": category,
                    "evidence": evidence_line or f"Mentioned in document text.",
                }
            )
    return found


def extract_skill_names(text: str) -> List[str]:
    return [item["name"] for item in extract_skills_with_evidence(text)]


def canonicalize_skill(name: str) -> Tuple[str, str]:
    """Map user-provided skill string to canonical (name, category) or preserve title case."""
    cleaned = name.strip()
    key = cleaned.lower()
    if key in CANONICAL_BY_LOWER:
        return CANONICAL_BY_LOWER[key]
    return (cleaned, "Other")


def group_skills_by_category(skills: List[Dict[str, str]]) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for item in skills:
        cat = item.get("category") or "Other"
        name = item.get("name") or ""
        if name:
            grouped.setdefault(cat, [])
            if name not in grouped[cat]:
                grouped[cat].append(name)
    return grouped
