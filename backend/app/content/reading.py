"""Seed content: short stories and passage comprehension."""

from typing import Any

# (title, text, [(prompt, options, answer_index, explanation)])
Item = tuple[str, str, list[tuple[str, list[str], int, str]]]

SHORT_STORIES: list[Item] = [
    ("The Umbrella",
     "Every morning, Mr Kapoor left a spare umbrella at the bus stop near his house. Most days "
     "it was gone by evening, and the next day he left another. His wife thought he was wasting "
     "money. One rainy afternoon, Mr Kapoor slipped on the wet road and hurt his ankle. A young "
     "student he had never met rushed over, held a familiar blue umbrella over him and helped "
     "him home. 'Someone kept leaving these at my stop,' she said. 'I wanted to return the "
     "favour.'",
     [("Why did Mr Kapoor leave umbrellas at the bus stop?", ["To sell them", "To help strangers", "He forgot them", "His wife asked him to"], 1,
       "He left them daily for anyone who needed one."),
      ("What happened on the rainy afternoon?", ["He lost his bag", "He missed the bus", "He hurt his ankle", "He met his wife"], 2,
       "He slipped and hurt his ankle."),
      ("What is the main message of the story?", ["Umbrellas are expensive", "Kindness returns", "Students are careless", "Rain is dangerous"], 1,
       "The student repaid his kindness.")]),
    ("The Interview Shirt",
     "Rahul's only formal shirt tore the night before his first job interview. The shops were "
     "closed. His roommate, who rarely spoke to him, quietly offered his own best shirt, which "
     "was a size too big. Rahul rolled up the sleeves, practised his answers once more and went "
     "to the interview. He got the job. On his first payday, he bought two new shirts: one for "
     "himself and one, in the right size, for his roommate.",
     [("What problem did Rahul have?", ["He was late", "His shirt tore", "He lost his CV", "He was ill"], 1,
       "His only formal shirt tore."),
      ("How did the roommate help?", ["Drove him", "Lent a shirt", "Fixed the shirt", "Gave money"], 1,
       "He offered his own best shirt."),
      ("What did Rahul do on his first payday?", ["Moved house", "Bought two shirts", "Threw a party", "Saved all his money"], 1,
       "He bought one shirt for himself and one for his roommate.")]),
    ("The Quiet Winner",
     "In the school debate final, Ananya's opponent spoke loudly and confidently, and the "
     "audience cheered. Ananya spoke softly but used clear facts, answered every point her "
     "opponent made and finished exactly on time. The judges awarded her the trophy. Later, "
     "one judge explained that confidence is important, but evidence and listening matter "
     "more in a real argument.",
     [("How did Ananya's opponent speak?", ["Softly", "Loudly and confidently", "Very slowly", "Without notes"], 1,
       "The opponent spoke loudly and confidently."),
      ("Why did Ananya win?", ["She was louder", "She used evidence and answered each point", "The audience voted for her", "Her opponent left"], 1,
       "Judges valued evidence and listening."),
      ("The word 'evidence' is closest in meaning to:", ["opinion", "proof", "volume", "speed"], 1,
       "Evidence means facts that prove something.")]),
    ("The Night Market",
     "Every Friday, Fatima sold homemade pickles at the night market. Sales were slow until she "
     "started offering small free tasting cups and telling customers the story of her "
     "grandmother's recipes. Within two months, people were queuing at her stall. A local "
     "restaurant owner tasted her mango pickle and placed a large monthly order.",
     [("What did Fatima sell?", ["Bread", "Pickles", "Flowers", "Clothes"], 1, "She sold homemade pickles."),
      ("What changed her sales?", ["Lower prices", "Free tastings and stories", "A new stall", "Advertising on TV"], 1,
       "Tasting cups and her grandmother's story attracted customers."),
      ("Who placed a large order?", ["A school", "A restaurant owner", "Her grandmother", "A supermarket"], 1,
       "A local restaurant owner ordered monthly.")]),
    ("The Broken Clock",
     "The clock in the village square had been stuck at 4:15 for ten years. Visitors laughed at "
     "it, but the villagers used it as their meeting place: 'See you under the clock.' When the "
     "council finally repaired it, people complained. They missed their joke. In the end, the "
     "council painted a second, unmoving clock face showing 4:15 on the other side of the tower.",
     [("How long had the clock been stuck?", ["One year", "Five years", "Ten years", "Fifteen years"], 2,
       "It was stuck for ten years."),
      ("How did villagers feel about the repair?", ["Delighted", "They complained", "They didn't notice", "Angry at visitors"], 1,
       "They missed their joke and complained."),
      ("What did the council do in the end?", ["Broke the clock again", "Painted a second clock face at 4:15", "Removed the tower", "Moved the clock"], 1,
       "They painted an unmoving 4:15 face.")]),
]

PASSAGES: list[Item] = [
    ("Sleep and Learning",
     "Research consistently shows that sleep plays a central role in learning. During deep "
     "sleep, the brain replays and strengthens the memories formed during the day, moving them "
     "from short-term to long-term storage. Students who sleep fewer than six hours before an "
     "exam often perform worse than those who sleep well, even if they spent the extra hours "
     "studying. Experts therefore recommend spreading revision over several days rather than "
     "staying up all night before a test.",
     [("According to the passage, what happens during deep sleep?", ["The brain rests completely", "Memories are strengthened", "New facts are learned", "Dreams stop"], 1,
       "The brain replays and strengthens memories."),
      ("What do experts recommend?", ["Studying all night", "Spreading revision over several days", "Sleeping only four hours", "Avoiding exams"], 1,
       "They recommend spaced revision."),
      ("The word 'consistently' means:", ["rarely", "repeatedly and reliably", "recently", "surprisingly"], 1,
       "Consistently means repeatedly in the same way.")]),
    ("Electric Buses",
     "Several Indian cities have begun replacing diesel buses with electric ones. Electric buses "
     "produce no exhaust fumes and are much quieter, which improves air quality and reduces noise "
     "in crowded streets. However, they are more expensive to buy and require charging stations, "
     "which take time and money to build. City planners argue that lower fuel and maintenance "
     "costs will recover the higher purchase price within a few years.",
     [("Which is a benefit of electric buses mentioned in the passage?", ["They are cheaper to buy", "They are quieter", "They need no infrastructure", "They are faster"], 1,
       "They are much quieter and cleaner."),
      ("What is a disadvantage?", ["Noise", "Exhaust fumes", "Higher purchase price", "Low comfort"], 2,
       "They are more expensive to buy."),
      ("How will the higher price be recovered, according to planners?", ["Higher fares", "Lower fuel and maintenance costs", "Government taxes", "Advertising"], 1,
       "Savings on fuel and maintenance.")]),
    ("The Four-Day Week",
     "Some companies are experimenting with a four-day working week without reducing pay. Early "
     "trials report that employees feel less stressed and take fewer sick days, while "
     "productivity stays the same or even rises. Critics point out that the model may not suit "
     "every industry, especially services that must run every day, such as hospitals and "
     "public transport.",
     [("What did early trials report?", ["Lower pay", "Less stress and fewer sick days", "Lower productivity", "More overtime"], 1,
       "Employees were less stressed and took fewer sick days."),
      ("Why do critics doubt the model?", ["It is too expensive", "It may not suit every industry", "Workers dislike it", "It is illegal"], 1,
       "Daily services like hospitals may not fit."),
      ("The passage is mainly about:", ["Hospitals", "A new working arrangement", "Sick leave rules", "Public transport"], 1,
       "It discusses the four-day week.")]),
    ("Honeybees",
     "Honeybees communicate the location of food through a movement known as the waggle dance. "
     "The angle of the dance shows the direction of the flowers relative to the sun, and the "
     "length of the waggle indicates the distance. This system allows a colony to send many "
     "workers quickly to the richest sources of nectar, which is vital for the survival of the "
     "hive during winter.",
     [("What does the angle of the dance show?", ["Distance", "Direction relative to the sun", "Type of flower", "Amount of nectar"], 1,
       "The angle indicates direction."),
      ("What does the length of the waggle indicate?", ["Direction", "Distance", "Danger", "Time of day"], 1,
       "Length indicates distance."),
      ("Why is this system important?", ["It scares predators", "It helps the hive survive winter", "It attracts mates", "It builds the hive"], 1,
       "It helps gather nectar needed for winter.")]),
    ("Digital Payments",
     "Digital payments have grown rapidly in India over the past decade, driven by low-cost "
     "smartphones and instant transfer systems such as UPI. Small shopkeepers who once accepted "
     "only cash now display QR codes. While this has made transactions faster and more "
     "transparent, experts warn that users must protect their PINs and be careful of fraud "
     "calls asking them to share one-time passwords.",
     [("What drove the growth of digital payments?", ["Higher cash use", "Low-cost smartphones and instant transfers", "Bank closures", "New coins"], 1,
       "Cheap smartphones and systems like UPI."),
      ("What do experts warn about?", ["Slow transfers", "Sharing PINs and OTPs with fraudsters", "High fees", "QR codes breaking"], 1,
       "Users must protect PINs and avoid OTP fraud."),
      ("The word 'transparent' here means:", ["invisible", "easy to track and understand", "expensive", "fragile"], 1,
       "Transparent means open and traceable.")]),
]


def _build(module: str, items: list[Item]) -> list[dict[str, Any]]:
    built = []
    for i, (title, text, questions) in enumerate(items, start=1):
        built.append(
            {
                "key": f"{module}-{i}",
                "module": module,
                "difficulty": 1 + (i - 1) // 2,
                "data": {
                    "title": title,
                    "passage": text,
                    "questions": [
                        {"id": f"q{n}", "prompt": p, "options": o, "answer_index": a, "explanation": e}
                        for n, (p, o, a, e) in enumerate(questions, start=1)
                    ],
                },
            }
        )
    return built


def build() -> list[dict[str, Any]]:
    return _build("short_stories", SHORT_STORIES) + _build("passage_comprehension", PASSAGES)
