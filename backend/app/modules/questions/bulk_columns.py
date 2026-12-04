"""Bulk-upload columns per question type, named as in TF's `bulk-upload-template`.

One sheet named `QuestionSheet`. The base columns are on every template; the
type columns are added for the chosen type. Samples double as documentation.
"""

from app.domain.questions import (
    BANK_BLANK_TYPES,
    MATCH_TYPES,
    OPTION_TYPES,
    ORDER_TYPES,
    SPOKEN_TYPES,
    TEXT_BLANK_TYPES,
    WRITTEN_TYPES,
    QuestionType,
)

T = QuestionType
SHEET = "QuestionSheet"
MAX_OPTIONS = 10
OPTION_COLUMNS = [f"option{k}" for k in "ABCDEFGHIJ"]

BASE_COLUMNS: list[tuple[str, str]] = [
    ("componentName", "Component (skill) title or key, e.g. Grammar. Required."),
    ("moduleName", "Module title or key inside that component. Required."),
    ("areaName", "Area title or key inside the module. Optional."),
    ("topicName", "Topic title or key inside the area. Optional (needs an area)."),
    ("questionTitle", "Short unique title within the module. Required, 3-500 characters."),
    ("questionType", "One of the question types. Blank means MCQ."),
    ("difficultyLevel", "EASY, MEDIUM or HARD. Blank means EASY."),
    ("applications", "Course keys the question is for (e.g. PLACEMENT, IELTS), comma separated. Blank means PLACEMENT."),
    ("status", "DRAFT or APPROVED (NEW is read as DRAFT). Only approved questions reach students."),
    ("marks", "Marks for a fully right answer. Blank means 1."),
    ("duration", "Seconds allowed for the question. Blank means 60."),
    ("questionDescription", "The question text. Use ${blank} where a blank goes."),
    ("instructions", "Optional instructions shown above the question."),
    ("paragraphTitle", "Title of a saved passage to show with the question. Optional."),
    ("keywords", "Optional tags, comma separated."),
    ("questionImages", "Image file names inside the media zip, separated by |. Optional."),
    ("audioScript", "What the student hears, read aloud by the app. Listening types need it."),
]

OPTION_TYPE_COLUMNS = [
    ("isMultiAnswer", "TRUE if more than one option is correct."),
    ("isShuffleOption", "TRUE to shuffle the options for each student."),
    ("correctOptionLimit", "Multi-answer only: most options a student may tick."),
    *[(c, "Option text (fill from A; at least two).") for c in OPTION_COLUMNS],
    ("correctOptions", "Correct option letters, comma separated, e.g. A or A,C."),
    ("passage", "Reading comprehension: the passage text (or use paragraphTitle)."),
    ("answerExplanation", "Why the answer is right. Shown after the test if allowed."),
]
BLANK_COLUMNS = [
    ("blanksJson", 'JSON list, one entry per ${blank} in order, e.g. [{"blankId":"b1","blankAnswer":"went","alternateAnswers":["had gone"]}]'),
    ("answerExplanation", "Why the answers are right."),
]
CHOICE_BLANK_COLUMNS = [
    ("isShuffleOption", "TRUE to shuffle options."),
    ("blanksJson", 'JSON list, e.g. [{"blankId":"b1","options":{"A":"a","B":"an"},"correctOptions":["B"]}]'),
    ("answerExplanation", "Why the answers are right."),
]
BANK_COLUMNS = [
    ("isShuffleOption", "TRUE to shuffle the word bank."),
    *[(c, "Word bank entry (fill from A).") for c in OPTION_COLUMNS],
    ("blanksJson", 'JSON list, e.g. [{"blankId":"b1","correctOptions":["C"]}]'),
    ("stepsJson", 'Flow chart only: JSON list of steps, e.g. ["Apply online", "Attend ${blank}"]'),
    ("answerExplanation", "Why the answers are right."),
]
MATCH_COLUMNS = [
    ("isShuffleOption", "TRUE to shuffle the right column."),
    ("matchingOptionsLHS", "Left items, e.g. A:Inheritance|B:Polymorphism"),
    ("matchingOptionsRHS", "Right items, e.g. 1:Reuse code|2:Many forms"),
    ("correctMatching", "Pairs, e.g. A=1|B=2"),
    ("leftColumnLabel", "Optional heading for the left column."),
    ("rightColumnLabel", "Optional heading for the right column."),
    ("answerExplanation", "Why the matches are right."),
]
ORDER_COLUMNS = [
    ("orderedPieces", "The pieces in the correct order, separated by |, e.g. She|has been working|here|since 2020. 3 to 20 pieces."),
    ("answerExplanation", "Why this order is right."),
]
WRITTEN_COLUMNS = [
    ("rubricCriteria", "What the AI checks, separated by |, e.g. Clear structure|Polite tone"),
    ("rubricInstructions", "Optional extra guidance for the AI scorer."),
    ("maxWords", "Optional word limit."),
    ("passage", "Passage recall: the passage to read (or use paragraphTitle)."),
    ("passageViewTime", "Passage recall: seconds the passage is shown."),
    ("answerExplanation", "A model answer (helps the AI and is shown after the test if allowed)."),
]
SPOKEN_COLUMNS = [
    ("speakingTime", "Seconds the student may speak."),
    ("preparationTime", "Seconds to prepare before speaking."),
    ("replayLimit", "How many times the audio may be replayed (0-5)."),
    ("referenceText", "What the audio says, or the sentence to repeat. Used for scoring, never shown."),
    ("rubricCriteria", "What the AI checks, separated by |."),
    ("answerExplanation", "A model answer."),
]


def columns_for(qtype: QuestionType) -> list[tuple[str, str]]:
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        extra = OPTION_TYPE_COLUMNS
    elif qtype in TEXT_BLANK_TYPES:
        extra = BLANK_COLUMNS
    elif qtype == T.FILL_IN_THE_BLANKS:
        extra = CHOICE_BLANK_COLUMNS
    elif qtype in BANK_BLANK_TYPES:
        extra = BANK_COLUMNS
    elif qtype in MATCH_TYPES:
        extra = MATCH_COLUMNS
    elif qtype in ORDER_TYPES:
        extra = ORDER_COLUMNS
    elif qtype in WRITTEN_TYPES:
        extra = WRITTEN_COLUMNS
    elif qtype in SPOKEN_TYPES:
        extra = SPOKEN_COLUMNS
    else:
        extra = []
    seen: set[str] = set()
    out = []
    for name, note in [*BASE_COLUMNS, *extra]:
        if name not in seen:
            seen.add(name)
            out.append((name, note))
    return out


def sample_row(qtype: QuestionType) -> dict[str, object]:
    base: dict[str, object] = {
        "componentName": "Grammar", "moduleName": "Grammar", "questionType": qtype.value,
        "difficultyLevel": "EASY", "applications": "PLACEMENT", "status": "DRAFT", "marks": 1, "duration": 60,
    }
    if qtype in OPTION_TYPES or qtype == T.SELECT_IN_PASSAGE:
        base.update(questionTitle="Article before university", questionDescription="She is studying at ___ university.",
                    optionA="a", optionB="an", optionC="the", optionD="no article", correctOptions="A",
                    answerExplanation='"University" starts with a consonant sound, so "a" is correct.')
    elif qtype in TEXT_BLANK_TYPES:
        base.update(questionTitle="Past tense of go", questionDescription="Yesterday I ${blank} to the office early.",
                    blanksJson='[{"blankId":"b1","blankAnswer":"went"}]')
    elif qtype == T.FILL_IN_THE_BLANKS:
        base.update(questionTitle="Choose the article", questionDescription="It was ${blank} honour to meet you.",
                    blanksJson='[{"blankId":"b1","options":{"A":"a","B":"an"},"correctOptions":["B"]}]')
    elif qtype in BANK_BLANK_TYPES:
        base.update(questionTitle="Complete the summary", questionDescription="The team ${blank} the deadline and ${blank} the client.",
                    optionA="missed", optionB="met", optionC="informed",
                    blanksJson='[{"blankId":"b1","correctOptions":["B"]},{"blankId":"b2","correctOptions":["C"]}]')
        if qtype == T.FLOW_CHART_COMPLETION:
            base.update(questionDescription="Complete the hiring process.",
                        stepsJson='["Apply online", "Attend the ${blank}", "Receive the ${blank}"]',
                        optionA="interview", optionB="offer", optionC="invoice",
                        blanksJson='[{"blankId":"b1","correctOptions":["A"]},{"blankId":"b2","correctOptions":["B"]}]')
    elif qtype in MATCH_TYPES:
        base.update(questionTitle="Match the words", questionDescription="Match each word with its meaning.",
                    matchingOptionsLHS="A:Punctual|B:Diligent", matchingOptionsRHS="1:Hard-working|2:On time",
                    correctMatching="A=2|B=1")
    elif qtype in ORDER_TYPES:
        base.update(moduleName="Jumbled Sentences", questionTitle="Present perfect continuous order",
                    questionDescription="Put the words in order to make a correct sentence.",
                    orderedPieces="She|has been working|here|since 2020")
    elif qtype in WRITTEN_TYPES:
        base.update(componentName="Writing", moduleName="Email Writing", questionTitle="Confirm an interview slot",
                    questionDescription="Write an email confirming your interview on Monday at 10 am.",
                    rubricCriteria="Clear purpose|Polite tone|Correct grammar", maxWords=150)
    elif qtype in SPOKEN_TYPES:
        base.update(componentName="Speaking", moduleName="Sentence Repeating", questionTitle="Introduce yourself",
                    questionDescription="Introduce yourself in about one minute.", speakingTime=60)
    return base
