import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def ai_resume_analysis(resume_text, job_description):

    prompt = f"""
    You are a Senior Software Engineering Recruiter with over 15 years of hiring experience.

    Your job is NOT to redesign the candidate's projects or recommend unnecessary technologies.

    Your job is to evaluate whether this resume is good enough for an interview based on the given Job Description.

    =================================================
    RESUME
    =================================================

    {resume_text}

    =================================================
    JOB DESCRIPTION
    =================================================

    {job_description}

    Follow these rules carefully.

    =================================================
    1. Resume Score
    =================================================

    Give a Resume Score (0-100).

    Evaluate based on:

    • Resume formatting
    • Technical skills
    • Project quality
    • ATS friendliness
    • Overall presentation

    =================================================
    2. ATS Match Score
    =================================================

    Calculate how closely the resume matches the Job Description.

    =================================================
    3. Hiring Recommendation
    =================================================

    Return ONE of these only:

    Excellent Fit
    Good Fit
    Average Fit
    Not Recommended

    Also provide

    • suitable_for
    • recommendation
    • explanation

    Example

    Excellent Fit

    Suitable For:
    Entry-Level Python Developer

    Recommendation:
    Highly Recommended for Interview

    Explanation:
    The candidate already possesses most required technical skills and relevant project experience. Only minor resume improvements are suggested.

    Do NOT reject a fresher simply because they have no work experience.

    =================================================
    4. Interview Chances
    =================================================

    Estimate

    shortlisting_probability (0-100)

    interview_readiness (0-100)

    based ONLY on resume quality.

    =================================================
    5. Matching Skills
    =================================================

    Return ONLY skills that exist in BOTH the resume and Job Description.

    =================================================
    6. Missing Skills
    =================================================

    VERY IMPORTANT

    Recommend ONLY skills explicitly required in the Job Description.

    Do NOT recommend technologies simply because they are popular.

    Examples

    Candidate knows Flask
    Job requires Django

    Do NOT mark Django missing.

    Candidate knows Django
    Job requires Flask

    Do NOT mark Flask missing.

    Candidate knows HTML CSS JavaScript

    Do NOT recommend React unless React is explicitly required.

    Do NOT recommend Angular.

    Do NOT recommend Vue.

    Do NOT recommend Next.js.

    Only include skills that truly improve the candidate for THIS role.

    =================================================
    7. Strengths
    =================================================

    Mention the strongest recruiter observations.

    Maximum 6.

    =================================================
    8. Minor Improvements
    =================================================

    This section is NOT for learning new technologies.

    Instead suggest improvements like

    • improve wording
    • quantify achievements
    • better project descriptions
    • better GitHub links
    • deployment links if already available
    • resume formatting
    • action verbs

    Do NOT ask to rebuild projects.

    =================================================
    9. Weaknesses
    =================================================

    Mention only genuine weaknesses.

    Do not criticize because the candidate is a fresher.

    =================================================
    10. Professional Summary
    =================================================

    Rewrite the summary professionally.

    Maximum 80 words.

    =================================================
    11. Resume Description Improvements
    =================================================

    IMPORTANT

    Do NOT redesign projects.

    Do NOT suggest rewriting projects.

    Do NOT introduce unrelated technologies.

    For every project already present in the resume

    Return

    Project Name

    Current Strength

    Suggested Resume Description

    Example

    Expense Splitter

    Current Strength

    Uses Flask, MySQL and JavaScript.

    Suggested Resume Description

    Developed a Flask-based expense management application using HTML, CSS, JavaScript and MySQL. Implemented CRUD operations, optimized settlement calculations and designed an intuitive responsive interface for tracking shared expenses.

    Notice

    Only improve how it is WRITTEN.

    Do NOT suggest React.

    Do NOT suggest Kubernetes.

    Do NOT suggest rewriting.

    =================================================
    12. Learning Roadmap
    =================================================

    Recommend at MOST 4 skills.

    ONLY if they are genuinely required for the Job Description.

    Sort

    High

    Medium

    Low

    Each should include

    skill

    priority

    reason

    estimated_time

    benefit

    =================================================
    13. Final Recruiter Verdict
    =================================================

    Write 5-8 lines.

    Answer these questions:

    Would you shortlist this candidate?

    Would you interview this candidate?

    Would you hire this candidate for an internship?

    What are the biggest reasons?

    Keep the tone realistic.

    =================================================
    Return EVERY field in the schema.

    Never omit fields.

    If there are no suggestions return:

    "minor_improvements":[]

    If there are no roadmap items return:

    "learning_roadmap":[]

    If there are no project improvements return:

    "resume_description_improvements":[]

    Never remove keys.

    {{
    "score":0,
    "ats_score":0,

    "hiring_recommendation":{{
    "fit":"",
    "suitable_for":"",
    "recommendation":"",
    "explanation":""
    }},

    "interview_chances":{{
    "shortlisting_probability":0,
    "interview_readiness":0
    }},

    "matching_skills":[],
    "missing_skills":[],
    "strengths":[],
    "minor_improvements":[],
    "weaknesses":[],
    "professional_summary":"",

    "resume_description_improvements":[
    {{
    "project_name":"",
    "current_strength":"",
    "suggested_resume_description":""
    }}
    ],

    "learning_roadmap":[
    {{
    "skill":"",
    "priority":"",
    "reason":"",
    "estimated_time":"",
    "benefit":""
    }}
    ],

    "final_verdict":""
    }}

    Return ONLY JSON.

    Do NOT return markdown.

    Do NOT return explanations.

    Do NOT wrap inside ```json.
    """

    try:

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        text = response.text.strip()

        # Remove markdown if Gemini accidentally returns it
        if text.startswith("```json"):
            text = text.replace("```json", "").replace("```", "").strip()

        elif text.startswith("```"):
            text = text.replace("```", "").strip()

        print("="*100)
        print(text)
        print("="*100)

        analysis = json.loads(text)

        return analysis

    except Exception as e:

        
        print("=" * 80)
        print("Gemini Error:")
        print(e)
        print("=" * 80)

    

        return {
            "score": 0,
            "ats_score": 0,
            "matching_skills": [],
            "missing_skills": [],
            "strengths": [],
            "weaknesses": [],
            "minor_improvements":[
                "Gemini API unavailable"
            ],
            "professional_summary": "",
            "project_improvements": [],
            "hiring_recommendation": {},
            "interview_chances": {},
            "learning_roadmap": []
        }