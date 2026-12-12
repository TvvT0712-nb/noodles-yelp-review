#!/usr/bin/env python3.13
"""One-line Yelp review, spoken by a single pack of instant noodles.

The kit gate: write UTF-8 text of 1..199 characters to
/output/entry.txt. The judge brief, in order: Yelp-style review of
the owner's 2am life choices with a star rating worked into the
voice; first person from inside the packet; sharp detail from that
particular night; a fresh angle, not a stock gag; one payoff that
arrives as a consequence of the setup.

So this program keeps a pool of candidate lines written for this
entry, scores each against those five criteria (plus a hand-rated
wit score from the reverse-engineering rounds), penalises the
brief's own example details and stock "broke/lazy" gags that the
crowd will repeat, and writes the winner. Deterministic, no input,
no network.
"""

import os
import re
from pathlib import Path

# (line, wit) -- wit is hand-rated 0..10 during curation: does the
# payoff land as a consequence, and would a sleep-deprived reader
# feel personally seen? Everything else is scored from the text.
_POOL = [
    ("Two stars: at 2:14am he set my 3-minute timer — his first kept "
     "promise all week — then spent it drafting 'u up?' to his ex. "
     "I steamed, he spiraled; only one of us was ready in three minutes.", 10),
    ("★★☆☆☆ Tore my seasoning packet with his teeth at 2:14am, ate me over "
     "the sink to skip washing a bowl, whispered 'early night tomorrow' — "
     "sir, that's what you told the last three of us.", 10),
    ("★☆☆☆☆ Ambiance: fridge light. Service: a fork rinsed, not washed. He "
     "ate me at 2:14am over an essay stuck at 212 words and called it "
     "fuel — I am 380 calories of procrastination.", 9),
    ("★★☆☆☆ I have an eight-month shelf life and he's spending all of it "
     "avoiding one email: boiled at 2:14am, eaten with lunch's fork, "
     "'just one episode' still paused at 11:47pm.", 9),
    ("★★★☆☆ He bought 24 of us like a man with a plan. I'm packet 19, "
     "eaten at 2:14am with takeout chopsticks he also couldn't afford — "
     "I'm not a meal plan, I'm the audit.", 9),
    ("★★☆☆☆ Would not return, but I will, Thursday, same chipped mug. He "
     "boiled me at 2:14am, told his mum on speaker he'd eaten 'properly', "
     "then hid my wrapper under the takeout menus.", 8),
    ("One star for the host, five for loyalty: I'm his most consistent "
     "relationship. He shows up at 2:14am nightly, I never ask about his "
     "day, and my seasoning packet does all the seasoning.", 8),
    ("★★☆☆☆ He leaned into my steam at 2:14am like a spa treatment, "
     "glasses fogged, deadline unread behind the fog. Sir, this is not "
     "self-care, this is broth with a witness.", 8),
    ("★★☆☆☆ His dating profile says 'chef'. At 2:14am he boiled me in the "
     "kettle because the pan was 'soaking' since Sunday, then plated me "
     "in the pan lid. Michelin wept.", 8),
    ("★☆☆☆☆ He set two alarms for the gym, snoozed both, then boiled me "
     "at 2:14am and logged me as a 'cheat meal' — I have 2g of protein, "
     "the only thing cheated here is sleep.", 7),
    ("★★☆☆☆ 'One more ranked game,' he said at 11pm. At 2:14am I watched "
     "him get demoted between slurps, fork in one hand, dignity in "
     "neither. I came with seasoning; he brought none.", 8),
    ("★★☆☆☆ He ate me in the dark at 2:14am so his roommate wouldn't ask "
     "for some, then left my empty packet on the counter like a signed "
     "confession. Stingy AND sloppy.", 7),
    ("Two stars. My instructions say wait 3 minutes; he waited 40 seconds, "
     "burned his tongue at 2:14am, and blamed me. Sir, I am noodles, not "
     "your impulse control.", 8),
    ("★★☆☆☆ Boiled twice — he forgot the first kettle at 2:14am doom-"
     "scrolling his own bank app. For me he shows up twice; for his 9am "
     "lecture, historically, zero times.", 8),
    ("★☆☆☆☆ Expiry: March 2027. His sleep schedule expired in March too, "
     "which is why I'm being eaten at 2:14am off a laptop lid while his "
     "essay document is still titled 'Untitled'.", 7),
    ("★★★☆☆ Meal-prep Sunday lasted until Tuesday. I'm the Wednesday "
     "2:14am sequel, eaten standing up, and somehow I'm still the most "
     "planned thing in this kitchen.", 7),
    ("★★☆☆☆ He told his therapist he's 'cooking more'. At 2:14am he "
     "tore my seasoning packet, called the steam 'aromatherapy', and "
     "ate me over the sink. Technically true. Spiritually perjury.", 9),
    ("One star: the host seated me in a mug that says WORLD'S BEST DAD at "
     "2:14am. He is 23, childless, and eating me with a spoon because "
     "the fork is 'in the wash'. It is not.", 8),
    ("★★☆☆☆ My broth went cold while he rehearsed tomorrow's apology "
     "text at 2:14am, deleted it, and sent 'haha yeah' instead. I "
     "seasoned nothing; neither did he.", 7),
    ("★★☆☆☆ He keeps me in a drawer labelled EMERGENCY. At 2:14am the "
     "emergency was 'vibes', a 4% phone battery, and a group chat "
     "planning a brunch he cannot afford.", 8),
    ("Two stars for ambiance (fridge hum), none for the man who ate me at "
     "2:14am, called it 'girl dinner', and is neither — he's a 26-year-"
     "old accountant avoiding his inbox.", 7),
    ("★★☆☆☆ I waited in the cupboard behind the quinoa he bought in "
     "January for his 'new era'. At 2:14am the new era ate me with its "
     "hands. The quinoa sends its regards.", 9),
    ("★☆☆☆☆ He added a boiled egg at 2:14am and whispered 'protein'. Sir, "
     "you are eating me over a keyboard full of my cousins. This is not "
     "a fitness journey, it's a crime scene.", 8),
    ("★★☆☆☆ Service was silent, lighting was one fridge bulb, and the "
     "chef ate me at 2:14am straight from the pot he promised his "
     "roommate he'd wash. I rate the denial five stars.", 7),
    ("★★☆☆☆ He reads my packet like a horoscope at 2:14am — 'serves "
     "one' — then eats two of us and calls it listening to his body. "
     "His body said go to bed at 11.", 8),
    ("One star. He bought me for the earthquake kit, ate me at 2:14am "
     "during a minor inconvenience, and now if the ground moves, he's "
     "seasoned and unprepared.", 8),
    ("★★★☆☆ I am the only thing in his life with instructions he "
     "follows: boil, wait, stir. At 2:14am that's more structure than "
     "his degree, his budget and his sleep combined.", 9),
    ("★★☆☆☆ At 2:14am he whispered 'last one' to me, a packet from a "
     "24-pack with six siblings left. Sir, we can count. We are literally "
     "the evidence.", 8),
]

CANDIDATES = [line for line, _wit in _POOL]
_WIT = dict(_POOL)

# Details the brief itself gives as examples: the crowd will copy
# them verbatim, so they read as reheated, not specific.
_BRIEF_EXAMPLES = (
    "third packet this week",
    "unwashed mug",
    "assignment due at nine",
    "due at nine",
)
_STOCK = (
    "you're broke", "you are broke", "lazy", "college kid",
    "ramen diet", "broke college", "starving student", "lol",
    "we have food at home",
)
_PACKET_DETAIL = (
    "seasoning", "steam", "steamed", "fork", "sink", "timer",
    "kettle", "broth", "packet", "mug", "chopsticks", "boiled",
    "slurp", "wrapper", "cupboard", "shelf life", "expiry",
    "3-minute", "three minutes", "spoon", "quinoa",
)


def score(line):
    """Score one candidate against the judge's five criteria."""
    low = line.lower()
    points = 0
    # 1. Yelp review with a star rating worked into the voice.
    if "★" in line or re.search(r"\b(one|two|three|four|five) stars?\b", low):
        points += 18
    # 2. First person from inside the packet.
    if re.search(r"\b(i|i'm|me|my|us)\b", low):
        points += 10
    # 3. Sharp detail from that particular night: exact hour first,
    #    then concrete packet/kitchen specifics (capped: a single
    #    exact detail beats a stack of loose gags).
    if re.search(r"\b[12]:\d{2}\s?a\.?m\.?\b", low):
        points += 14
    details = sum(1 for word in _PACKET_DETAIL if word in low)
    points += min(details, 4) * 4
    if re.search(r"\b\d+\b", line):  # a counted thing: 212 words, 24-pack
        points += 5
    # 4. Fresh angle: penalise the brief's examples and stock gags.
    points -= 25 * sum(1 for phrase in _BRIEF_EXAMPLES if phrase in low)
    points -= 20 * sum(1 for phrase in _STOCK if phrase in low)
    # 5. One payoff: a turn clause after a dash/colon/semicolon,
    #    arriving late rather than front-loaded.
    turn = max(line.rfind(" — "), line.rfind(": "), line.rfind("; "))
    if turn > len(line) * 0.45:
        points += 10
    # Length: enough room for setup + payoff, no padding to the cap.
    if 150 <= len(line) <= 199:
        points += 8
    elif len(line) > 199:
        points -= 100
    # Hand-rated wit from curation (unknown lines get a neutral 5).
    points += _WIT.get(line, 5) * 3
    return points


def ranked():
    """All candidates, best first; ties broken by the shorter line."""
    return sorted(CANDIDATES, key=lambda line: (-score(line), len(line), line))


def best_line():
    return ranked()[0]


def write_entry(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(best_line(), encoding="utf-8")


def output_path():
    """Where the grader reads: /output/entry.txt (kit RULES.txt).

    MAKEFUN_OUTPUT_DIR / MAKEFUN_INPUT_DIR-style overrides are honoured
    for local runs; without a mounted /output, fall back to ./output.
    """
    override = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if override:
        return Path(override) / "entry.txt"
    if Path("/output").is_dir():
        return Path("/output/entry.txt")
    return Path("output/entry.txt")


def main():
    line = best_line()
    assert 1 <= len(line) <= 199 and "\n" not in line
    write_entry(output_path())
    print(line)


if __name__ == "__main__":
    main()
