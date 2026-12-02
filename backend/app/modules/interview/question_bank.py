"""Roles and an offline question bank used when AI generation is unavailable."""

import random

QUESTIONS_PER_INTERVIEW = 7

ROLES: dict[str, str] = {
    "frontend": "Frontend Developer (React, TypeScript, CSS, web performance)",
    "backend": "Backend Developer (APIs, databases, scalability, security)",
    "full_stack": "Full-Stack Developer (frontend, backend, deployment)",
    "data_analyst": "Data Analyst (SQL, Excel, dashboards, business insight)",
    "data_scientist": "Data Scientist (statistics, machine learning, experimentation)",
    "devops": "DevOps Engineer (CI/CD, cloud, containers, monitoring)",
    "qa": "QA / Test Engineer (test design, automation, quality processes)",
    "product_manager": "Product Manager (discovery, prioritisation, stakeholders)",
    "hr": "HR Executive (recruitment, employee relations, policies)",
    "sales": "Sales Executive (prospecting, negotiation, targets)",
    "customer_support": "Customer Support Executive (empathy, problem solving, communication)",
    "general": "Graduate / fresher role (general aptitude and attitude)",
}

EXPERIENCE_LEVELS: dict[str, str] = {
    "fresher": "Fresher / final-year student",
    "junior": "1-3 years of experience",
    "mid": "3-5 years of experience",
    "senior": "5+ years of experience",
}

GENERAL = [
    "Tell me about yourself and why you are interested in this role.",
    "Describe a time you had to explain a technical or complex idea to someone non-technical.",
    "Tell me about a mistake you made at work or in a project and what you learned from it.",
    "Describe a situation where you disagreed with a teammate. How did you resolve it?",
    "Tell me about a time you had to meet a tight deadline. What did you do?",
    "What is an achievement you are most proud of, and why?",
    "Where do you see yourself in three years?",
    "How do you prioritise when you have several urgent tasks at once?",
]

ROLE_SPECIFIC: dict[str, list[str]] = {
    "frontend": [
        "How would you improve the loading speed of a slow web page?",
        "Explain how you manage state in a large React application.",
        "How do you make a web application accessible to all users?",
    ],
    "backend": [
        "How would you design an API that must handle a sudden spike in traffic?",
        "Explain how you would secure a REST API that handles user data.",
        "When would you choose a NoSQL database over a relational one?",
    ],
    "full_stack": [
        "Walk me through how you would build and deploy a small web app from scratch.",
        "How do you decide what logic belongs on the client and what on the server?",
        "Describe how you debug an issue that spans the frontend and the backend.",
    ],
    "data_analyst": [
        "How would you explain a surprising drop in a key metric to a manager?",
        "Describe a dashboard you built and the decisions it supported.",
        "How do you check that your data is clean and reliable?",
    ],
    "data_scientist": [
        "How do you know whether a machine learning model is good enough to ship?",
        "Explain overfitting to a business stakeholder.",
        "Describe how you would design an A/B test for a new feature.",
    ],
    "devops": [
        "How would you set up a CI/CD pipeline for a new service?",
        "Describe how you would respond to a production outage at 2 a.m.",
        "How do you decide what to monitor and alert on?",
    ],
    "qa": [
        "How do you decide what to automate and what to test manually?",
        "Describe a critical bug you found and how you reported it.",
        "How would you test a login page?",
    ],
    "product_manager": [
        "How do you decide which feature to build next?",
        "Describe a time you said no to a stakeholder request.",
        "How would you measure the success of a new feature?",
    ],
    "hr": [
        "How would you handle a conflict between two employees?",
        "How do you assess cultural fit during a hiring process?",
        "Describe how you would improve employee onboarding.",
    ],
    "sales": [
        "How do you handle a customer who says your product is too expensive?",
        "Sell me a product you use every day.",
        "Describe how you recover after missing a monthly target.",
    ],
    "customer_support": [
        "How would you calm down an angry customer on the phone?",
        "Describe a time you went beyond expectations for a customer.",
        "How do you handle a question you don't know the answer to?",
    ],
    "general": [
        "Why should we hire you over other candidates?",
        "How do you keep learning new skills?",
        "Describe a team project from college and your role in it.",
    ],
}


def fallback_questions(role: str) -> list[str]:
    """Deterministic-length question set when the AI generator is unavailable."""
    rng = random.SystemRandom()
    general = rng.sample(GENERAL[1:], 3)
    specific = ROLE_SPECIFIC.get(role, ROLE_SPECIFIC["general"])
    return [GENERAL[0], *general, *specific][:QUESTIONS_PER_INTERVIEW]
