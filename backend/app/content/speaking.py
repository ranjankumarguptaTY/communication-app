"""Seed content: speaking and listening modules."""

from typing import Any

SENTENCE_REPEATING = [
    "The meeting has been moved to Thursday afternoon.",
    "Please send me the final report before you leave today.",
    "Our team delivered the project two weeks ahead of schedule.",
    "Could you explain the main idea in simpler words?",
    "I usually take the train because it is faster than driving.",
    "The new policy will affect everyone who works remotely.",
    "She thanked the customer for their patience and quick reply.",
    "We need to review the budget before making any decisions.",
    "Learning a language takes time, practice and a little courage.",
    "If the weather improves, we will continue the tour tomorrow.",
    "The library extends its opening hours during the exam season.",
    "He apologised for the delay and promised to fix the issue.",
]

SENTENCE_READING = [
    "Technology has changed the way people communicate with each other.",
    "A healthy breakfast gives you the energy to focus throughout the morning.",
    "The company announced a significant investment in renewable energy.",
    "Effective leaders listen carefully before they make important decisions.",
    "Although the task was difficult, the students completed it successfully.",
    "Regular exercise improves both physical health and mental wellbeing.",
    "The museum's latest exhibition attracted thousands of curious visitors.",
    "Clear communication prevents misunderstandings in the workplace.",
    "Our customer support team is available twenty-four hours a day.",
    "Scientists believe the discovery could transform modern medicine.",
    "Punctuality is considered a sign of respect in many cultures.",
    "The architect presented an innovative design for the new campus.",
]

JUST_A_MINUTE = [
    "Should every student learn to code at school? Why or why not?",
    "Describe a person who has inspired you and explain how.",
    "Is working from home better than working in an office?",
    "What is the most useful skill you have learned outside the classroom?",
    "How has social media changed the way young people make friends?",
    "If you could improve one thing about your city, what would it be?",
    "Talk about a challenge you faced and how you overcame it.",
    "Should public transport be free for everyone?",
    "What makes a good team member?",
    "Do you think artificial intelligence will create more jobs than it removes?",
]

STORY_RETELLING = [
    (
        "The Lost Wallet",
        "On a busy Monday morning, Priya found a brown wallet on the seat of her bus. Inside "
        "were a driving licence, some cash and a photograph of a young girl. Instead of "
        "keeping the money, Priya got off at the next stop and walked to the police station. "
        "The officer called the owner, an elderly man named Mr Rao, who had been searching "
        "for the wallet all morning. The photograph was of his granddaughter, and it was the "
        "only copy he had. The next week, Mr Rao visited Priya's office with a box of sweets "
        "and a handwritten thank-you note.",
    ),
    (
        "The Late Presentation",
        "Arjun had prepared for weeks to present his idea to the company's directors. On the "
        "day of the presentation, his laptop refused to start. With only ten minutes left, he "
        "borrowed a whiteboard marker and drew his plan by hand. He explained each step "
        "slowly and answered every question honestly. The directors were impressed by how "
        "calmly he handled the problem, and they approved his project. Arjun later said that "
        "the broken laptop taught him to know his ideas well enough to explain them anywhere.",
    ),
    (
        "The Community Garden",
        "An empty plot behind an apartment building had been full of rubbish for years. One "
        "spring, a retired teacher named Meera asked her neighbours to help her clean it. At "
        "first only three people came, but every weekend more joined. They planted tomatoes, "
        "herbs and flowers, and the children built a small fence. By summer, the garden was "
        "producing so many vegetables that the residents started sharing them with a nearby "
        "shelter. The building now holds a harvest festival there every year.",
    ),
    (
        "The Wrong Train",
        "Daniel was travelling to an important job interview in another city. Tired after a "
        "late night, he boarded the wrong train and only noticed when it stopped in a small "
        "town. Instead of panicking, he called the company, explained what had happened and "
        "asked whether the interview could be held by video. The manager agreed. Daniel "
        "found a quiet café, borrowed their wifi and completed the interview on time. He got "
        "the job, and the manager told him his honesty and problem-solving had made the "
        "difference.",
    ),
    (
        "The Night Shift",
        "Leena worked night shifts as a nurse in a city hospital. One night, the power failed "
        "during a storm and the backup generator was slow to start. Leena quickly organised "
        "torches, checked every patient on her ward and kept them calm by talking to them. "
        "When the lights came back twenty minutes later, nobody had been harmed. The hospital "
        "later updated its emergency plan based on the steps Leena had taken.",
    ),
    (
        "The Bicycle Repair",
        "Ten-year-old Sam wanted to join his friends on a weekend cycling trip, but his old "
        "bicycle had a broken chain and a flat tyre. His family could not afford a new one. "
        "Sam watched online videos, borrowed tools from a neighbour and spent three evenings "
        "repairing it. When the weekend came, his bicycle worked perfectly. His neighbour was "
        "so impressed that he asked Sam to help fix bicycles for other children in the area.",
    ),
]


def build() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for i, text in enumerate(SENTENCE_REPEATING, start=1):
        items.append(
            {"key": f"sentence_repeating-{i}", "module": "sentence_repeating",
             "difficulty": 1 + (i - 1) // 4, "data": {"text": text}}
        )
    for i, text in enumerate(SENTENCE_READING, start=1):
        items.append(
            {"key": f"sentence_reading-{i}", "module": "sentence_reading",
             "difficulty": 1 + (i - 1) // 4, "data": {"text": text}}
        )
    for i, prompt in enumerate(JUST_A_MINUTE, start=1):
        items.append(
            {"key": f"just_a_minute-{i}", "module": "just_a_minute",
             "difficulty": 2, "data": {"prompt": prompt, "seconds": 60}}
        )
    for i, (title, story) in enumerate(STORY_RETELLING, start=1):
        items.append(
            {"key": f"story_retelling-{i}", "module": "story_retelling",
             "difficulty": 2, "data": {"title": title, "story": story, "seconds": 90}}
        )
    return items
