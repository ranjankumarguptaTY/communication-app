"""Seed content: grammar, error identification and jumbled sentences."""

from typing import Any

# (prompt, options, answer_index, explanation)
Q = tuple[str, list[str], int, str]

GRAMMAR_SETS: list[tuple[str, list[Q]]] = [
    ("Tenses", [
        ("She ___ in Pune since 2019.", ["lives", "has lived", "is living", "lived"], 1,
         "'Since' + a starting point needs the present perfect: has lived."),
        ("By the time we arrived, the film ___.", ["already started", "has already started", "had already started", "was starting"], 2,
         "An action finished before another past action uses the past perfect."),
        ("I ___ to the gym every morning.", ["go", "am going", "gone", "goes"], 0,
         "Habits use the present simple; 'I' takes the base form."),
        ("Look! It ___ outside.", ["snows", "is snowing", "snowed", "has snow"], 1,
         "An action happening now uses the present continuous."),
        ("This time tomorrow, I ___ on a beach.", ["will lie", "will be lying", "lie", "am lie"], 1,
         "An action in progress at a future time uses the future continuous."),
    ]),
    ("Articles and determiners", [
        ("She is ___ honest person.", ["a", "an", "the", "no article"], 1,
         "'Honest' begins with a vowel sound (silent h), so use 'an'."),
        ("___ sun rises in the east.", ["A", "An", "The", "No article"], 2,
         "Unique things take 'the'."),
        ("I don't have ___ money left.", ["many", "much", "few", "a few"], 1,
         "'Money' is uncountable, so use 'much' in negatives."),
        ("There are ___ apples in the basket.", ["a little", "much", "a few", "less"], 2,
         "'Apples' is countable plural, so use 'a few'."),
        ("He plays ___ guitar beautifully.", ["a", "an", "the", "no article"], 2,
         "Musical instruments usually take 'the' after 'play'."),
    ]),
    ("Prepositions", [
        ("The meeting is ___ Monday.", ["in", "on", "at", "by"], 1, "Days take 'on'."),
        ("She was born ___ 1998.", ["in", "on", "at", "since"], 0, "Years take 'in'."),
        ("We'll meet ___ 6 p.m.", ["in", "on", "at", "for"], 2, "Clock times take 'at'."),
        ("He is good ___ mathematics.", ["in", "at", "on", "with"], 1, "The phrase is 'good at'."),
        ("I have been waiting ___ two hours.", ["since", "for", "from", "during"], 1,
         "A length of time takes 'for'."),
    ]),
    ("Subject-verb agreement", [
        ("Neither the manager nor the employees ___ happy.", ["is", "are", "was", "be"], 1,
         "With 'neither...nor', the verb agrees with the nearer subject (employees)."),
        ("Each of the students ___ a laptop.", ["have", "has", "are having", "were having"], 1,
         "'Each' is singular."),
        ("The news ___ surprising.", ["were", "are", "was", "have been"], 2,
         "'News' is uncountable and takes a singular verb."),
        ("My family ___ planning a trip.", ["are", "is", "were", "be"], 1,
         "Collective nouns usually take a singular verb in formal English."),
        ("Bread and butter ___ my favourite breakfast.", ["are", "is", "were", "have"], 1,
         "A single idea joined by 'and' takes a singular verb."),
    ]),
    ("Conditionals", [
        ("If it rains, we ___ at home.", ["stay", "will stay", "would stay", "stayed"], 1,
         "First conditional: if + present, will + verb."),
        ("If I ___ rich, I would travel the world.", ["am", "was", "were", "be"], 2,
         "Second conditional uses 'were' for all subjects in formal English."),
        ("If she had studied, she ___ the exam.", ["would pass", "will pass", "would have passed", "passed"], 2,
         "Third conditional: had + past participle, would have + past participle."),
        ("Unless you hurry, you ___ the bus.", ["miss", "will miss", "would miss", "missed"], 1,
         "'Unless' means 'if not' and follows first-conditional form."),
        ("If you heat ice, it ___.", ["melts", "will melt", "would melt", "melted"], 0,
         "Zero conditional for general truths: present + present."),
    ]),
    ("Modals and voice", [
        ("You ___ wear a seatbelt; it's the law.", ["might", "must", "could", "may"], 1,
         "Legal obligation uses 'must'."),
        ("The report ___ by the team yesterday.", ["completed", "was completed", "has completed", "is completing"], 1,
         "Past passive: was/were + past participle."),
        ("She ___ speak four languages when she was ten.", ["can", "could", "may", "must"], 1,
         "Past ability uses 'could'."),
        ("The new bridge ___ next year.", ["will build", "will be built", "is building", "builds"], 1,
         "Future passive: will be + past participle."),
        ("You ___ have told me earlier! (criticism)", ["should", "must", "can", "will"], 0,
         "'Should have' + past participle criticises a past action."),
    ]),
]

# (sentence split into 4 parts, answer_index; 4 = "No error", explanation)
ERROR_SETS: list[list[tuple[list[str], int, str]]] = [
    [
        (["Each of the girls", "have submitted", "their assignment", "on time."], 1, "'Each' is singular: 'has submitted'."),
        (["She is one of those people", "who always", "arrive early", "to work."], 4, "Correct: 'who' refers to 'people' (plural)."),
        (["He did not knew", "the answer", "to the last", "question."], 0, "After 'did not' use the base form: 'know'."),
        (["The furnitures", "in this room", "are very", "old."], 0, "'Furniture' is uncountable: 'The furniture ... is'."),
    ],
    [
        (["I am living", "in Chennai", "since", "five years."], 2, "Use 'for' with a duration and the present perfect."),
        (["Neither of the answers", "is", "correct", "."], 4, "Correct: 'neither' takes a singular verb."),
        (["She has", "less friends", "than her", "brother."], 1, "Countable nouns take 'fewer', not 'less'."),
        (["The manager asked", "that every employee", "attends", "the training."], 2, "After 'asked that' use the subjunctive 'attend'."),
    ],
    [
        (["Despite of the rain,", "the match", "continued", "as planned."], 0, "'Despite' takes no 'of'."),
        (["He is", "more taller", "than his", "father."], 1, "'Taller' is already comparative."),
        (["The team", "has finished", "its work", "early today."], 4, "Correct as written."),
        (["Please", "discuss about", "the issue", "with your manager."], 1, "'Discuss' takes a direct object: 'discuss the issue'."),
    ],
    [
        (["One of my friend", "is moving", "to Canada", "next month."], 0, "'One of' takes a plural noun: 'my friends'."),
        (["We", "look forward to", "meet you", "soon."], 2, "'Look forward to' is followed by -ing: 'meeting'."),
        (["If I would have known,", "I would", "have helped", "you."], 0, "Third conditional: 'If I had known'."),
        (["The data", "shows", "a clear", "trend."], 4, "Correct: 'data' as a mass noun takes a singular verb."),
    ],
    [
        (["She speaks", "English", "very good", "."], 2, "Use the adverb 'well' to modify a verb."),
        (["Hardly had I", "reached the station", "when the train", "left."], 4, "Correct inversion after 'hardly'."),
        (["He returned back", "from Delhi", "last", "night."], 0, "'Return' already means 'come back'."),
        (["Everyone", "must bring", "their own", "lunch."], 4, "Correct: singular 'their' is accepted."),
    ],
    [
        (["The informations", "you sent", "were", "useful."], 0, "'Information' is uncountable: 'The information ... was'."),
        (["I prefer tea", "than", "coffee", "."], 1, "'Prefer' takes 'to': 'prefer tea to coffee'."),
        (["Unless you", "don't hurry,", "you will", "be late."], 1, "'Unless' already means 'if not': 'Unless you hurry'."),
        (["Both the brothers", "are", "engineers", "."], 4, "Correct as written."),
    ],
]

JUMBLED = [
    "The project was completed before the deadline.",
    "She has been working here for three years.",
    "Could you please send me the updated schedule?",
    "We should leave early to avoid the traffic.",
    "My manager appreciated the effort our team made.",
    "Reading every day can improve your vocabulary.",
    "The customer asked for a refund on the damaged product.",
    "They decided to postpone the meeting until next week.",
    "Although it was raining, the match continued.",
    "He explained the problem clearly to the whole class.",
    "Our flight was delayed because of the heavy fog.",
    "Good communication builds trust between colleagues.",
]


def _questions(items: list[Q]) -> list[dict[str, Any]]:
    return [
        {"id": f"q{n}", "prompt": p, "options": o, "answer_index": a, "explanation": e}
        for n, (p, o, a, e) in enumerate(items, start=1)
    ]


def build() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for i, (topic, questions) in enumerate(GRAMMAR_SETS, start=1):
        items.append(
            {"key": f"grammar-{i}", "module": "grammar", "difficulty": 1 + (i - 1) // 2,
             "data": {"title": topic, "questions": _questions(questions)}}
        )
    for i, rows in enumerate(ERROR_SETS, start=1):
        questions = [
            {"id": f"q{n}", "prompt": " ".join(parts), "options": [*parts, "No error"],
             "answer_index": answer, "explanation": explanation}
            for n, (parts, answer, explanation) in enumerate(rows, start=1)
        ]
        items.append(
            {"key": f"error_identification-{i}", "module": "error_identification",
             "difficulty": 1 + (i - 1) // 2,
             "data": {"title": f"Spot the error · Set {i}", "questions": questions}}
        )
    for i, sentence in enumerate(JUMBLED, start=1):
        items.append(
            {"key": f"jumbled_sentences-{i}", "module": "jumbled_sentences",
             "difficulty": 1 + (i - 1) // 4, "data": {"answer": sentence}}
        )
    return items
