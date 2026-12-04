"""Starter IELTS content: a few original questions per section, in the IELTS question pool.

Written for Rhetora (not taken from any exam paper). Listening questions carry a
script the browser reads aloud, so they work before real recordings are uploaded.
Each section's questions sit under an existing catalogue module, in an "IELTS ..."
area with the exam's parts as topics, so analytics can tell them apart.
"""

from typing import Any

# (module key, area) added to the catalogue if missing. Topics are the exam's parts.
AREAS: dict[str, dict[str, Any]] = {
    "story_retelling": {"key": "ielts_listening", "title": "IELTS Listening", "topics": [
        {"key": "part_1", "title": "Part 1 - everyday conversation"},
        {"key": "part_2", "title": "Part 2 - everyday monologue"},
        {"key": "part_3", "title": "Part 3 - academic discussion"},
        {"key": "part_4", "title": "Part 4 - academic lecture"},
    ]},
    "passage_comprehension": {"key": "ielts_reading", "title": "IELTS Academic Reading", "topics": [
        {"key": "academic_passage", "title": "Academic passage"},
    ]},
    "essay_writing": {"key": "ielts_writing", "title": "IELTS Writing", "topics": [
        {"key": "task_1", "title": "Task 1 - describe information"},
        {"key": "task_2", "title": "Task 2 - essay"},
    ]},
    "just_a_minute": {"key": "ielts_speaking", "title": "IELTS Speaking", "topics": [
        {"key": "part_1", "title": "Part 1 - introduction and interview"},
        {"key": "part_2", "title": "Part 2 - long turn (cue card)"},
        {"key": "part_3", "title": "Part 3 - discussion"},
    ]},
}

PASSAGE_TITLE = "IELTS sample: The return of urban bees"
PASSAGE_TEXT = """A Ten years ago, few city councils would have spent money on insects. Today, many European and Asian cities run programmes to bring wild bees back into their streets and parks. The change began when researchers noticed that some cities held a surprising variety of bee species, sometimes more than the farmland around them.

B The reason appears to be the mix of plants. Modern farms often grow a single crop across very large fields, so bees find plenty of food for a few weeks and almost nothing for the rest of the year. Gardens, roadside verges and balconies, by contrast, flower at different times, giving bees a steadier supply of pollen and nectar from spring until autumn.

C Not every effort has helped. In several cities, the number of hives kept by hobby beekeepers rose so quickly that honeybees began to compete with wild species for the same flowers. A study in one capital found that wild bee numbers fell in the districts with the most rooftop hives. Some councils now limit new hives and plant more flowers instead.

D The most successful programmes are cheap. Leaving grass uncut on some verges until late summer, choosing native plants for public beds and avoiding pesticides in parks have all been linked to more species within two or three years. Residents are often asked to record the bees they see, which gives scientists data they could not afford to collect alone.

E Researchers warn that cities cannot replace the countryside. Many bee species need conditions that streets will never offer, such as undisturbed sandy ground for nesting. However, they argue that a network of small green spaces can link larger habitats and help populations move as the climate changes."""


def _q(title: str, qtype: str, module: str, component: str, area: str, topic: str, **kw: Any) -> dict[str, Any]:
    return {
        "question_title": title, "type": qtype, "applications": ["ielts"], "status": "approved",
        "component": component, "module": module, "area": area, "topic": topic,
        "difficulty_level": kw.pop("difficulty_level", "medium"), **kw,
    }


def _listening(title: str, qtype: str, topic: str, script: str, **kw: Any) -> dict[str, Any]:
    return _q(title, qtype, "story_retelling", "listening", "ielts_listening", topic,
              resource={"image_ids": [], "audio_id": None, "audio_script": script}, replay_limit=1, **kw)


def _reading(title: str, qtype: str, **kw: Any) -> dict[str, Any]:
    return _q(title, qtype, "passage_comprehension", "reading", "ielts_reading", "academic_passage", **kw)


LISTENING: list[dict[str, Any]] = [
    _listening(
        "IELTS Listening Part 1: booking a cooking class", "NOTE_COMPLETION", "part_1",
        "Good morning, Riverside Community Centre. Hello, I'd like to book a place on the Thai cooking class. "
        "Of course. The next course starts on the fourteenth of March and runs on Wednesday evenings. "
        "Can I take your surname? It's Harlow, H A R L O W. Thank you. And a phone number? It's 0 7 7 0 0, 9 1 4, 3 6 2. "
        "The course costs ninety-five pounds, and that includes all the ingredients. Please bring an apron. "
        "Classes are held in room twelve, on the first floor.",
        question_description="Complete the booking notes. Write ONE WORD AND/OR A NUMBER for each answer.\n"
        "Course: Thai cooking\nStart date: ${blank} March\nSurname: ${blank}\nCost: ${blank} pounds\nBring: an ${blank}",
        solution={"blanks": [
            {"blank_id": "b1", "blank_answer": "14", "alternate_answers": ["14th", "fourteenth"]},
            {"blank_id": "b2", "blank_answer": "Harlow"},
            {"blank_id": "b3", "blank_answer": "95", "alternate_answers": ["ninety-five"]},
            {"blank_id": "b4", "blank_answer": "apron"},
        ]},
        marks=4, duration=240, difficulty_level="easy",
    ),
    _listening(
        "IELTS Listening Part 1: why the caller chose this centre", "MCQ", "part_1",
        "So, how did you hear about our classes? Well, my neighbour recommended the pottery course last year, "
        "but what really decided it for me was the location. I can walk here from work in five minutes, "
        "so I won't need to drive in the evening traffic.",
        question_description="Why did the caller choose this community centre?",
        solution={"options": {"A": "A neighbour recommended it", "B": "It is close to her workplace", "C": "It has free parking"},
                  "correct_options": ["B"], "answer_explanation": "She says the location decided it: she can walk from work."},
        marks=1, duration=90, difficulty_level="easy",
    ),
    _listening(
        "IELTS Listening Part 2: the museum tour", "MCQ", "part_2",
        "Welcome to the city museum. Before we begin, a few changes to today's tour. The Egyptian gallery is closed "
        "for cleaning this morning, so we'll start with the maritime collection on the ground floor instead. "
        "The café on the second floor is open as usual, and the gift shop will close an hour early today, at four o'clock.",
        question_description="Where will the tour begin today?",
        solution={"options": {"A": "In the Egyptian gallery", "B": "In the maritime collection", "C": "In the café on the second floor"},
                  "correct_options": ["B"], "answer_explanation": "The Egyptian gallery is closed, so the tour starts with the maritime collection."},
        marks=1, duration=90,
    ),
    _listening(
        "IELTS Listening Part 3: planning a group presentation", "SENTENCE_COMPLETION", "part_3",
        "Tutor: So, how are you dividing the work on your presentation about water use? "
        "Maya: I'm going to collect the survey data, because I've done statistics before. "
        "Leo: And I'll design the slides. We think the most important point is that households waste more water than factories in our town. "
        "Tutor: Interesting. Make sure you finish a draft by Friday so I can give you feedback.",
        question_description="Complete the sentences. Write NO MORE THAN TWO WORDS for each answer.\n"
        "Maya will be responsible for the ${blank}.\nThe students' main point is that ${blank} waste more water than factories.\n"
        "The tutor wants a draft by ${blank}.",
        solution={"blanks": [
            {"blank_id": "b1", "blank_answer": "survey data", "alternate_answers": ["data", "survey"]},
            {"blank_id": "b2", "blank_answer": "households", "alternate_answers": ["homes"]},
            {"blank_id": "b3", "blank_answer": "Friday"},
        ]},
        marks=3, duration=240,
    ),
    _listening(
        "IELTS Listening Part 4: lecture on sleep and memory", "SHORT_ANSWERS", "part_4",
        "Today's lecture looks at sleep and memory. Early studies suggested that memories are strengthened mainly during deep sleep, "
        "the stage that dominates the first half of the night. More recent work shows that dreaming sleep, which is more common "
        "towards morning, matters for learning skills such as playing an instrument. In one experiment, students who slept "
        "for eight hours after practising a melody improved by around twenty per cent, while those who stayed awake did not improve at all.",
        question_description="Answer the questions. Write NO MORE THAN TWO WORDS AND/OR A NUMBER for each answer.\n"
        "Which stage of sleep happens mostly in the first half of the night? ${blank}\n"
        "By how much did the students who slept improve (per cent)? ${blank}",
        solution={"blanks": [
            {"blank_id": "b1", "blank_answer": "deep sleep", "alternate_answers": ["deep"]},
            {"blank_id": "b2", "blank_answer": "20", "alternate_answers": ["twenty", "20%", "20 per cent"]},
        ]},
        marks=2, duration=180, difficulty_level="hard",
    ),
]

READING: list[dict[str, Any]] = [
    _reading(
        "IELTS Reading: why cities can suit bees", "READING_COMPREHENSION",
        question_description="According to paragraph B, why can cities support more bee species than farmland?",
        solution={"options": {
            "A": "Cities are warmer than the countryside",
            "B": "City plants flower at different times through the year",
            "C": "Farms use more pesticides than cities",
            "D": "Cities have more beekeepers",
        }, "correct_options": ["B"], "answer_explanation": "Paragraph B: gardens and verges flower at different times, giving a steadier food supply."},
        marks=1, duration=120,
    ),
    _reading(
        "IELTS Reading: rooftop hives - true, false or not given (1)", "IDENTIFYING_INFORMATION",
        question_description="In some districts, a large number of rooftop hives was linked to fewer wild bees.",
        solution={"correct_options": ["A"], "answer_explanation": "Paragraph C reports wild bee numbers fell where rooftop hives were most common."},
        marks=1, duration=90,
    ),
    _reading(
        "IELTS Reading: cheap programmes - true, false or not given (2)", "IDENTIFYING_INFORMATION",
        question_description="The most effective bee programmes are also the most expensive ones.",
        solution={"correct_options": ["B"], "answer_explanation": "Paragraph D says the most successful programmes are cheap."},
        marks=1, duration=90,
    ),
    _reading(
        "IELTS Reading: residents and data - true, false or not given (3)", "IDENTIFYING_INFORMATION",
        question_description="Residents who record bees are paid by the council.",
        solution={"correct_options": ["C"], "answer_explanation": "The passage says residents record bees but never mentions payment."},
        marks=1, duration=90,
    ),
    _reading(
        "IELTS Reading: summary of the passage", "SUMMARY_COMPLETION",
        question_description="Complete the summary. Choose NO MORE THAN TWO WORDS from the passage for each answer.\n"
        "Some councils now limit new ${blank} and plant more flowers. Leaving grass uncut until late ${blank} has been linked "
        "to more species. Many bees nest in undisturbed ${blank} ground, which cities rarely offer.",
        solution={"blanks": [
            {"blank_id": "b1", "blank_answer": "hives"},
            {"blank_id": "b2", "blank_answer": "summer"},
            {"blank_id": "b3", "blank_answer": "sandy"},
        ]},
        marks=3, duration=240,
    ),
]

WRITING: list[dict[str, Any]] = [
    _q(
        "IELTS Writing Task 2: working from home", "ESSAY", "essay_writing", "writing", "ielts_writing", "task_2",
        question_description="Some people believe that working from home benefits both employees and employers. "
        "Others think it creates more problems than it solves.\n\nDiscuss both views and give your own opinion.",
        instructions="Write at least 250 words. You have 40 minutes.",
        rubric={"criteria": ["Task response", "Coherence and cohesion", "Lexical resource", "Grammatical range and accuracy"],
                "instructions": "Mark as an IELTS Writing Task 2 examiner would; both views must be discussed and an opinion given."},
        max_words=450, marks=9, duration=2400,
    ),
    _q(
        "IELTS Writing Task 2: public transport", "ESSAY", "essay_writing", "writing", "ielts_writing", "task_2",
        question_description="In many cities, governments spend large amounts of money on new roads. Some people argue "
        "this money should be spent on public transport instead.\n\nTo what extent do you agree or disagree?",
        instructions="Write at least 250 words. You have 40 minutes.",
        rubric={"criteria": ["Task response", "Coherence and cohesion", "Lexical resource", "Grammatical range and accuracy"],
                "instructions": "Mark as an IELTS Writing Task 2 examiner would; a clear position must run through the essay."},
        max_words=450, marks=9, duration=2400, difficulty_level="hard",
    ),
    _q(
        "IELTS Writing Task 1: library visits by age group", "DESCRIPTIVE", "essay_writing", "writing", "ielts_writing", "task_1",
        question_description="The table shows the average number of visits per person to a city library in 2015 and 2025, by age group.\n\n"
        "Age group | 2015 | 2025\nUnder 18 | 14 | 9\n18-35 | 6 | 8\n36-60 | 5 | 6\nOver 60 | 11 | 15\n\n"
        "Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
        instructions="Write at least 150 words. You have 20 minutes.",
        rubric={"criteria": ["Task achievement", "Coherence and cohesion", "Lexical resource", "Grammatical range and accuracy"],
                "instructions": "Mark as an IELTS Academic Writing Task 1 examiner would; an overview of the main trends is required."},
        max_words=300, marks=9, duration=1200,
    ),
]

SPEAKING: list[dict[str, Any]] = [
    _q(
        "IELTS Speaking Part 1: your hometown", "DISCUSSION", "just_a_minute", "speaking", "ielts_speaking", "part_1",
        question_description="Let's talk about where you live. Describe your hometown. What do you like most about it, "
        "and is there anything you would change?",
        rubric={"criteria": ["Fluency and coherence", "Lexical resource", "Grammatical range and accuracy", "Pronunciation"]},
        speaking_time=60, marks=9, duration=120, difficulty_level="easy",
    ),
    _q(
        "IELTS Speaking Part 2: a skill you learned", "CUE_CARD", "just_a_minute", "speaking", "ielts_speaking", "part_2",
        question_description="Describe a skill you learned that took a long time.\n\nYou should say:\n- what the skill was\n"
        "- why you wanted to learn it\n- how you learned it\nand explain how you felt when you could finally do it well.",
        rubric={"criteria": ["Fluency and coherence", "Lexical resource", "Grammatical range and accuracy", "Pronunciation"]},
        preparation_time=60, speaking_time=120, marks=9, duration=240,
    ),
    _q(
        "IELTS Speaking Part 3: learning and technology", "DISCUSSION", "just_a_minute", "speaking", "ielts_speaking", "part_3",
        question_description="Do you think technology has made it easier or harder for people to learn new skills? "
        "Give reasons and examples.",
        rubric={"criteria": ["Fluency and coherence", "Lexical resource", "Grammatical range and accuracy", "Pronunciation"]},
        speaking_time=90, marks=9, duration=150, difficulty_level="hard",
    ),
]

# Reading questions after the first use the passage; the seeder links them by title.
PASSAGE_QUESTIONS = {q["question_title"] for q in READING}
QUESTIONS: list[dict[str, Any]] = LISTENING + READING + WRITING + SPEAKING
