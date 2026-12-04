"""The skills and modules seeded on first start.

After the first boot these live in MongoDB and are edited from the admin
console; changing this file does not touch an existing database.
"""

from app.domain.catalog import Dimension, ModuleDef, SkillDef

D = Dimension

DEFAULT_SKILLS: tuple[SkillDef, ...] = (
    SkillDef("speaking", "Speaking", "Pronunciation, fluency and spoken answers.", 10),
    SkillDef("listening", "Listening", "Understanding and retelling what you hear.", 20),
    SkillDef("reading", "Reading", "Comprehension of stories and passages.", 30),
    SkillDef("writing", "Writing", "Essays and professional emails.", 40),
    SkillDef("grammar", "Grammar", "Accuracy, syntax and error spotting.", 50),
)

RUBRIC_STORY_RETELLING = (
    "Task: the learner listened to a story and retold it in their own words. "
    "Assess comprehension (are the key events, characters and outcome correct?), "
    "fluency, and thoroughness (how much of the story was covered, in order)."
)
RUBRIC_EMAIL = (
    "Task: the learner wrote a professional email for the given workplace scenario. "
    "Assess writing (subject line, greeting, clear purpose, structure, professional tone, "
    "appropriate sign-off; does it accomplish the scenario's goal?) and grammar."
)

DEFAULT_MODULES: tuple[ModuleDef, ...] = (
    ModuleDef(
        key="sentence_repeating", title="Sentence Repeating",
        description="Listen to a sentence once, then repeat it from memory.",
        skill="speaking", tags=("Pronunciation", "Memory", "Fluency"),
        dimensions=(D.PRONUNCIATION, D.FLUENCY, D.ATTENTION), order=10,
    ),
    ModuleDef(
        key="sentence_reading", title="Sentence Reading",
        description="Read sentences aloud with clear pronunciation and intonation.",
        skill="speaking", tags=("Pronunciation", "Fluency", "Accuracy"),
        dimensions=(D.PRONUNCIATION, D.FLUENCY), order=20,
    ),
    ModuleDef(
        key="just_a_minute", title="Just a Minute",
        description="Speak for up to a minute on an open-ended question.",
        skill="speaking", tags=("Critical Thinking", "Fluency", "Confidence"),
        dimensions=(D.FLUENCY, D.THOROUGHNESS, D.VOCABULARY, D.GRAMMAR), order=30,
    ),
    ModuleDef(
        key="story_retelling", title="Story Retelling",
        description="Listen to a story, then retell it in your own words.",
        skill="listening", tags=("Comprehension", "Fluency", "Memory"),
        dimensions=(D.COMPREHENSION, D.FLUENCY, D.THOROUGHNESS), order=10,
    ),
    ModuleDef(
        key="short_stories", title="Short Stories",
        description="Read a short story and answer questions about it.",
        skill="reading", tags=("Comprehension", "Vocabulary", "Reading"),
        dimensions=(D.COMPREHENSION, D.VOCABULARY), order=10,
    ),
    ModuleDef(
        key="passage_comprehension", title="Passage Comprehension",
        description="Read a passage and answer comprehension questions.",
        skill="reading", tags=("Comprehension", "Analysis", "Attention"),
        dimensions=(D.COMPREHENSION, D.ATTENTION), order=20,
    ),
    ModuleDef(
        key="essay_writing", title="Essay Writing",
        description="Write a structured essay on a given topic.",
        skill="writing", tags=("Writing", "Organization", "Grammar"),
        dimensions=(D.WRITING, D.GRAMMAR, D.THOROUGHNESS, D.VOCABULARY), order=10,
    ),
    ModuleDef(
        key="email_writing", title="Email Writing",
        description="Compose professional emails for real workplace scenarios.",
        skill="writing", tags=("Writing", "Professional Tone", "Grammar"),
        dimensions=(D.WRITING, D.GRAMMAR), order=20,
    ),
    ModuleDef(
        key="grammar", title="Grammar",
        description="Practise grammar rules with targeted questions and explanations.",
        skill="grammar", tags=("Grammar", "Syntax", "Accuracy"),
        dimensions=(D.GRAMMAR,), order=10,
    ),
    ModuleDef(
        key="jumbled_sentences", title="Jumbled Sentences",
        description="Rearrange words into a meaningful, grammatical sentence.",
        skill="grammar", tags=("Grammar", "Syntax", "Logic"),
        dimensions=(D.GRAMMAR, D.ATTENTION), order=20,
    ),
    ModuleDef(
        key="error_identification", title="Error Identification",
        description="Spot the grammatical error in a sentence, or judge that there is none.",
        skill="grammar", tags=("Grammar", "Attention to Detail", "Accuracy"),
        dimensions=(D.GRAMMAR, D.ATTENTION), order=30,
    ),
)
