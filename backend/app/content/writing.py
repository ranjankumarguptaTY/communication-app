"""Seed content: essay and email writing modules."""

from typing import Any

ESSAYS = [
    "Some people believe that university education should be free for all students. "
    "Discuss the advantages and disadvantages, and give your own opinion.",
    "Remote work has become common in many industries. Is this a positive or negative "
    "development for employees and companies?",
    "Should governments invest more in public transport than in building new roads?",
    "Technology makes people more connected but also more isolated. To what extent do you agree?",
    "What are the most important qualities of a good leader? Use examples to support your answer.",
    "Many young people now learn skills from online videos instead of formal courses. "
    "Discuss the benefits and risks of this trend.",
    "Should plastic packaging be banned in supermarkets? Explain your view.",
    "Describe how your city could become more environmentally friendly in the next ten years.",
]

EMAILS = [
    ("You missed an important team meeting because of a family emergency.",
     "Write to your manager apologising, explaining briefly, and asking how to catch up."),
    ("A customer complained that their order arrived two weeks late and damaged.",
     "Reply as the customer support executive: apologise, explain next steps and offer a solution."),
    ("You want to request two days of leave next month for a family wedding.",
     "Write to your team lead requesting the leave and explaining how your work will be covered."),
    ("You have just finished an interview for a software developer role.",
     "Write a short thank-you email to the interviewer, reinforcing your interest in the role."),
    ("Your team needs a new projector for the training room.",
     "Write to the procurement department requesting it, with the reason and urgency."),
    ("A colleague helped you finish an urgent client report over the weekend.",
     "Write to thank them and copy your manager to recognise their effort."),
    ("You are organising a product demo for a new client next Tuesday.",
     "Write to the client to confirm the date, time, agenda and who will attend."),
    ("You found an error in an invoice you sent to a client last week.",
     "Write to the client explaining the error, apologising and attaching the corrected invoice."),
]


def build() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for i, prompt in enumerate(ESSAYS, start=1):
        items.append(
            {"key": f"essay_writing-{i}", "module": "essay_writing", "difficulty": 2,
             "data": {"prompt": prompt, "min_words": 150, "max_words": 400}}
        )
    for i, (scenario, prompt) in enumerate(EMAILS, start=1):
        items.append(
            {"key": f"email_writing-{i}", "module": "email_writing", "difficulty": 2,
             "data": {"scenario": scenario, "prompt": prompt, "min_words": 60, "max_words": 250}}
        )
    return items
