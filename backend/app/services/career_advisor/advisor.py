"""AI Career Gap Analysis and 30/60/90-day Personalized Roadmap.

Always distinguishes skills actually found in the candidate's resume from
AI/system-generated suggestions. Never invents courses or certifications.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.services.llm_adapter import llm_adapter
from app.utils.learning_catalog import get_certifications_for_skills, get_resources_for_skills
from app.utils.skills_taxonomy import canonicalize_skill

ROADMAP_DISCLAIMER = (
    "Skills labeled 'From Your Resume' were extracted from your uploaded document or confirmed profile. "
    "Missing skills, project suggestions, and weekly plans are system/AI-generated guidance based on "
    "discovered job requirements—not guaranteed career outcomes."
)

# Role-based fallback baseline ONLY when zero jobs exist in DB for the target role
_FALLBACK_BASELINE_SKILLS: Dict[str, List[str]] = {
    "full stack": ["TypeScript", "React", "Next.js", "Node.js", "PostgreSQL", "REST APIs", "Docker", "Git", "Unit Testing", "CI/CD"],
    "backend": ["Python", "FastAPI", "PostgreSQL", "Redis", "REST APIs", "Docker", "SQL", "Git", "System Design", "Pytest"],
    "frontend": ["TypeScript", "React", "Next.js", "Tailwind CSS", "HTML", "CSS", "REST APIs", "Git", "Jest", "Accessibility"],
    "data": ["Python", "SQL", "PostgreSQL", "pandas", "NumPy", "ETL", "Airflow", "Statistics", "Docker", "Data Analysis"],
    "ml": ["Python", "Machine Learning", "scikit-learn", "PyTorch", "NLP", "SQL", "Docker", "Statistics", "MLflow", "FastAPI"],
    "ai": ["Python", "LLMs", "NLP", "RAG", "PyTorch", "FastAPI", "Docker", "SQL", "Prompt Engineering", "Git"],
    "devops": ["Linux", "Docker", "Kubernetes", "Terraform", "AWS", "CI/CD", "GitHub Actions", "Prometheus", "Grafana", "Bash"],
    "software": ["Python", "SQL", "Git", "REST APIs", "Data Structures & Algorithms", "System Design", "Docker", "Unit Testing", "CI/CD", "Linux"],
}


def _baseline_skills_for_role(role: str) -> List[str]:
    low = role.lower()
    for key, skills in _FALLBACK_BASELINE_SKILLS.items():
        if key in low:
            return skills
    return _FALLBACK_BASELINE_SKILLS["software"]


def _build_project_ideas(target_role: str, focus_skills: List[str]) -> List[Dict[str, Any]]:
    picks = focus_skills[:6]
    if not picks:
        picks = ["REST APIs", "SQL", "Testing"]
    ideas = [
        {
            "title": f"End-to-End {target_role} Portfolio Project",
            "description": (
                f"Build and deploy a small, real-world web or API service for {target_role} use cases "
                f"incorporating {', '.join(picks[:3])}. Include automated tests, README architecture notes, and clear error handling."
            ),
            "skills_practiced": picks[:3],
            "difficulty": "intermediate",
            "origin": "ai_suggestion",
        },
        {
            "title": "Testing, Observability & Containerization Upgrade",
            "description": (
                f"Take an existing project from your GitHub and add production-grade quality: "
                f"unit/integration tests, structured logging, and reproducible setup using {', '.join(picks[1:4] or picks[:2])}."
            ),
            "skills_practiced": picks[1:4] or picks[:2],
            "difficulty": "beginner",
            "origin": "ai_suggestion",
        },
    ]
    if len(picks) >= 4:
        ideas.append({
            "title": f"Mini Capstone: Scaling & Design Case Study ({picks[3]})",
            "description": (
                f"Design a documented architecture case study solving a practical bottleneck using {', '.join(picks[3:6])}. "
                "Measure performance before and after so you can include real numbers on your resume."
            ),
            "skills_practiced": picks[3:6],
            "difficulty": "advanced",
            "origin": "ai_suggestion",
        })
    return ideas


def compute_skill_gap_analysis(
    *,
    existing_skills: List[str],
    target_role: str,
    jobs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    existing_canon = []
    seen_existing = set()
    for s in existing_skills:
        name, _ = canonicalize_skill(s)
        if name.lower() not in seen_existing:
            seen_existing.add(name.lower())
            existing_canon.append(name)

    demand_counter: Counter[str] = Counter()
    used_jobs_count = 0

    for job in jobs:
        job_skills = set(job.get("required_skills") or []) | set(job.get("preferred_skills") or [])
        if not job_skills:
            continue
        used_jobs_count += 1
        for sk in job_skills:
            canon, _ = canonicalize_skill(sk)
            demand_counter[canon] += 1

    data_note = ""
    if used_jobs_count > 0:
        data_note = f"Skill demand calculated directly from {used_jobs_count} real discovered job listing(s) in your database."
        ordered_demand = demand_counter.most_common(25)
    else:
        baseline = _baseline_skills_for_role(target_role)
        data_note = (
            "No active discovered jobs matched this target role yet. Showing common industry baseline skills "
            f"for '{target_role}' as system suggestions—run Live Job Discovery to ground this in live listings."
        )
        ordered_demand = [(sk, 1) for sk in baseline]
        used_jobs_count = 1

    missing_items: List[Dict[str, Any]] = []
    high_priority: List[str] = []
    matched_demand_count = 0

    for skill_name, count in ordered_demand:
        canon, category = canonicalize_skill(skill_name)
        pct = round(min(100.0, (count / max(1, used_jobs_count)) * 100.0), 1)
        if canon.lower() in seen_existing:
            matched_demand_count += 1
            continue
        priority = "high" if pct >= 50 or len(high_priority) < 4 else ("medium" if pct >= 25 else "low")
        if priority == "high":
            high_priority.append(canon)
        missing_items.append({
            "skill": canon,
            "category": category,
            "demand_count": count,
            "demand_percent": pct,
            "priority": priority,
            "origin": "market_suggestion",
        })

    total_tracked = max(1, len(ordered_demand))
    coverage = round((matched_demand_count / total_tracked) * 100.0, 1)

    gap_skill_names = [m["skill"] for m in missing_items[:12]]
    resources = get_resources_for_skills(gap_skill_names, limit=12)
    certs = get_certifications_for_skills(gap_skill_names, limit=5)
    projects = _build_project_ideas(target_role, gap_skill_names)

    return {
        "target_role": target_role,
        "jobs_analyzed": used_jobs_count if jobs else 0,
        "existing_skills": existing_canon,
        "missing_skills": missing_items,
        "high_priority_skills": high_priority[:8],
        "recommended_certifications": certs,
        "learning_resources": resources,
        "suggested_projects": projects,
        "coverage_percent": coverage,
        "data_note": data_note,
        "generated_at": datetime.now(timezone.utc),
    }


def _build_phase_weeks(start_week: int, focus_skills: List[str], hours_per_week: int, phase_theme: str) -> List[Dict[str, Any]]:
    weeks = []
    padded = list(focus_skills) if focus_skills else ["Core fundamentals", "Hands-on practice"]
    for i in range(4):
        wk_num = start_week + i
        skill_focus = padded[i % len(padded)]
        weeks.append({
            "week": f"Week {wk_num}",
            "focus": f"{skill_focus} — {phase_theme}",
            "hours": hours_per_week,
            "tasks": [
                f"Review official documentation and core patterns for {skill_focus}.",
                f"Implement one focused coding exercise or feature applying {skill_focus}.",
                "Write brief notes documenting trade-offs and common pitfalls.",
            ],
        })
    return weeks


async def generate_career_roadmap(
    *,
    existing_skills: List[str],
    target_role: str,
    jobs: List[Dict[str, Any]],
    hours_per_week: int = 10,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """Generate a structured 30/60/90-day career roadmap."""
    gap = compute_skill_gap_analysis(
        existing_skills=existing_skills,
        target_role=target_role,
        jobs=jobs,
    )
    suggested_skills = [m["skill"] for m in gap["missing_skills"][:9]]
    if not suggested_skills:
        suggested_skills = ["System Design", "Testing & Reliability", "Cloud Deployment"]

    p1 = suggested_skills[:3]
    p2 = suggested_skills[3:6] or suggested_skills[:2]
    p3 = suggested_skills[6:9] or suggested_skills[:2]

    phases = [
        {
            "phase": "Days 1-30",
            "goal": f"Close the highest-priority foundational gaps for {target_role} ({', '.join(p1)}).",
            "focus_skills": p1,
            "weekly_plan": _build_phase_weeks(1, p1, hours_per_week, "Foundations & Guided Build"),
            "deliverables": [
                f"Complete core documentation walkthroughs for {', '.join(p1)}.",
                "Build small working prototypes in a public GitHub repository.",
                "Update resume drafts strictly with skills you have genuinely practiced.",
            ],
        },
        {
            "phase": "Days 31-60",
            "goal": f"Build applied depth and integrate skills into a portfolio project ({', '.join(p2)}).",
            "focus_skills": p2,
            "weekly_plan": _build_phase_weeks(5, p2, hours_per_week, "Applied Project Integration"),
            "deliverables": [
                gap["suggested_projects"][0]["title"] if gap["suggested_projects"] else "Ship MVP portfolio project.",
                "Add automated unit/integration tests and clean error handling.",
                "Benchmark a real metric (latency, accuracy, or coverage) to quantify results.",
            ],
        },
        {
            "phase": "Days 61-90",
            "goal": f"Interview readiness, targeted applications, and production polish ({', '.join(p3)}).",
            "focus_skills": p3,
            "weekly_plan": _build_phase_weeks(9, p3, hours_per_week, "Production Polish & Applications"),
            "deliverables": [
                "Deploy your capstone project with clear architecture documentation.",
                "Refresh job discovery and tailor your resume to top 5 compatible live postings.",
                "Practice technical storytelling around your verified resume projects and trade-offs.",
            ],
        },
    ]
    method = "structured_planner"

    if use_llm and llm_adapter.available:
        system_prompt = (
            "Create a practical, realistic 30/60/90-day career roadmap in JSON. "
            "Never invent paid courses or fake certifications. Clearly ground plans in the provided skills."
        )
        user_prompt = (
            f"Target role: {target_role}\n"
            f"Hours per week: {hours_per_week}\n"
            f"Verified existing resume skills: {gap['existing_skills'][:20]}\n"
            f"Priority missing skills to build: {suggested_skills}\n\n"
            "Return JSON with key 'phases': array of 3 objects (Days 1-30, Days 31-60, Days 61-90), "
            "each containing: phase, goal, focus_skills (list), deliverables (list of 3 strings)."
        )
        llm_out = await llm_adapter.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
        if llm_out and isinstance(llm_out.get("phases"), list) and len(llm_out["phases"]) == 3:
            for idx, lphase in enumerate(llm_out["phases"]):
                if isinstance(lphase, dict):
                    if lphase.get("goal"):
                        phases[idx]["goal"] = str(lphase["goal"])[:300]
                    if isinstance(lphase.get("deliverables"), list) and lphase["deliverables"]:
                        phases[idx]["deliverables"] = [str(d)[:220] for d in lphase["deliverables"][:4]]
            method = f"structured_planner+llm:{llm_adapter.provider_name}"

    return {
        "target_role": target_role,
        "existing_skills_from_resume": gap["existing_skills"],
        "suggested_target_skills": suggested_skills,
        "phases": phases,
        "learning_resources": gap["learning_resources"],
        "suggested_projects": gap["suggested_projects"],
        "recommended_certifications": gap["recommended_certifications"],
        "generation_method": method,
        "disclaimer": ROADMAP_DISCLAIMER,
    }
