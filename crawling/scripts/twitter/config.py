from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BLIPBIRD_KEY = os.getenv("OPINIONS_BLIPBIRD_KEY", "").strip()
API_KEY = BLIPBIRD_KEY or os.getenv("TWITTER_API_KEY")
HOST = "https://api.blipbird.com" if BLIPBIRD_KEY else "https://api.twitterapi.io"
BASE_URL = f"{HOST}/twitter/tweet/advanced_search"

OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_FILE = OUTPUT_DIR / "ai_tweets_master.json"

# QUERIES = [
#     '(ChatGPT OR "Claude AI" OR "Gemini AI") (love OR hate OR useful OR useless OR amazing OR terrible) lang:en -is:retweet -is:reply',
#     '(ChatGPT OR "Claude AI" OR "Gemini AI") (review OR opinion OR recommend OR prefer) lang:en -is:retweet -is:reply',
#     '(ChatGPT vs Gemini OR ChatGPT vs Claude OR Gemini vs Claude) (better OR worse OR prefer) lang:en -is:retweet -is:reply',
#     '("AI assistant" OR "AI chatbot") (recommend OR review OR better OR worse) lang:en -is:retweet -is:reply',
#     '(ChatGPT OR Claude OR Gemini) (disappointed OR impressed OR overrated OR underrated) lang:en -is:retweet -is:reply',
# ]

# QUERIES = [
#     '(ChatGPT OR Claude OR Gemini) (love OR hate OR amazing OR terrible OR useful OR useless) lang:en -is:retweet -is:reply',

#     '(ChatGPT OR Claude OR Gemini) (prefer OR better OR worse OR recommend) lang:en -is:retweet -is:reply',

#     '(ChatGPT review OR Claude review OR Gemini review) lang:en -is:retweet -is:reply',

#     '(ChatGPT OR Claude OR Gemini) (bad OR disappointing OR useless OR overrated OR failed) lang:en -is:retweet -is:reply',

#     '(ChatGPT OR Claude OR Gemini) (impressed OR great OR best OR helpful OR powerful) lang:en -is:retweet -is:reply',

#     '(ChatGPT vs Claude OR ChatGPT vs Gemini OR Claude vs Gemini) (better OR worse OR prefer) lang:en -is:retweet -is:reply',

#     '("using ChatGPT" OR "using Claude" OR "using Gemini") (good OR bad OR useful OR useless OR better OR worse) lang:en -is:retweet -is:reply',

#     '(Gemini AI OR Gemini) (good OR bad OR better OR worse OR review) lang:en -is:retweet -is:reply',

#     '(Claude AI OR Claude) (good OR bad OR better OR worse OR review) lang:en -is:retweet -is:reply',
# ]
# QUERIES = [
#     # 🔵 Gemini boost
#     '(Gemini AI OR Gemini) (love OR hate OR amazing OR terrible OR useful OR useless) lang:en -is:retweet -is:reply',
#     '(Gemini AI OR Gemini) (better OR worse OR prefer OR recommend) lang:en -is:retweet -is:reply',
#     '(Gemini AI OR Gemini) (bad OR disappointing OR overrated OR failed) lang:en -is:retweet -is:reply',
#     '(Gemini AI OR Gemini) (impressed OR great OR helpful OR powerful) lang:en -is:retweet -is:reply',
#     '(Gemini review OR Gemini opinion) lang:en -is:retweet -is:reply',

#     # 🟣 Claude boost
#     '(Claude AI OR Claude) (love OR hate OR amazing OR terrible OR useful OR useless) lang:en -is:retweet -is:reply',
#     '(Claude AI OR Claude) (better OR worse OR prefer OR recommend) lang:en -is:retweet -is:reply',
#     '(Claude AI OR Claude) (bad OR disappointing OR overrated OR failed) lang:en -is:retweet -is:reply',
#     '(Claude AI OR Claude) (impressed OR great OR helpful OR powerful) lang:en -is:retweet -is:reply',
#     '(Claude review OR Claude opinion) lang:en -is:retweet -is:reply',
# ]
# QUERIES = [

#     # =========================
#     # 🧠 1. First-person usage (HIGH YIELD, low duplication)
#     # =========================
#     '(I use Gemini OR I use Claude) lang:en -is:retweet -is:reply',
#     '(I tried Gemini OR I tried Claude) lang:en -is:retweet -is:reply',
#     '(using Gemini OR using Claude) lang:en -is:retweet -is:reply',
#     '(just used Gemini OR just used Claude) lang:en -is:retweet -is:reply',

#     # =========================
#     # 💬 2. Reaction-based (strong sentiment, new phrasing)
#     # =========================
#     '(Gemini made me OR Claude made me) lang:en -is:retweet -is:reply',
#     '(Gemini surprised me OR Claude surprised me) lang:en -is:retweet -is:reply',
#     '(Gemini impressed me OR Claude impressed me) lang:en -is:retweet -is:reply',
#     '(Gemini disappointed me OR Claude disappointed me) lang:en -is:retweet -is:reply',

#     # =========================
#     # 🧪 3. Task-specific usage (different semantic space)
#     # =========================
#     '(Gemini for coding OR Claude for coding) lang:en -is:retweet -is:reply',
#     '(Gemini for writing OR Claude for writing) lang:en -is:retweet -is:reply',
#     '(Gemini for school OR Claude for school) lang:en -is:retweet -is:reply',
#     '(Gemini for studying OR Claude for studying) lang:en -is:retweet -is:reply',
#     '(Gemini for work OR Claude for work) lang:en -is:retweet -is:reply',

#     # =========================
#     # ⚠️ 4. Complaints / issues (high-quality negative sentiment)
#     # =========================
#     '(Gemini is broken OR Claude is broken) lang:en -is:retweet -is:reply',
#     '(Gemini is wrong OR Claude is wrong) lang:en -is:retweet -is:reply',
#     '(Gemini is slow OR Claude is slow) lang:en -is:retweet -is:reply',
#     '(Gemini sucks OR Claude sucks) lang:en -is:retweet -is:reply',
#     '(Gemini keeps failing OR Claude keeps failing) lang:en -is:retweet -is:reply',

#     # =========================
#     # 🔥 5. Praise / hype (strong positive sentiment)
#     # =========================
#     '(Gemini is insane OR Claude is insane) lang:en -is:retweet -is:reply',
#     '(Gemini is crazy good OR Claude is crazy good) lang:en -is:retweet -is:reply',
#     '(Gemini is powerful OR Claude is powerful) lang:en -is:retweet -is:reply',

#     # =========================
#     # 🔄 6. Switching behaviour (unique, low overlap)
#     # =========================
#     '(switched to Gemini OR switched to Claude) lang:en -is:retweet -is:reply',
#     '(switching from ChatGPT to Gemini OR switching from ChatGPT to Claude) lang:en -is:retweet -is:reply',
#     '(moved to Gemini OR moved to Claude) lang:en -is:retweet -is:reply',

#     # =========================
#     # 📊 7. Comparison (without better/worse to avoid duplicates)
#     # =========================
#     '(Gemini vs Claude difference) lang:en -is:retweet -is:reply',
#     '(Gemini vs Claude comparison) lang:en -is:retweet -is:reply',
#     '(difference between Gemini and Claude) lang:en -is:retweet -is:reply',

#     # =========================
#     # ❓ 8. Question-based (captures new unseen tweets)
#     # =========================
#     '(is Gemini good OR is Claude good) lang:en -is:retweet -is:reply',
#     '(should I use Gemini OR should I use Claude) lang:en -is:retweet -is:reply',
#     '(why is Gemini OR why is Claude) lang:en -is:retweet -is:reply',

#     # =========================
#     # 🧠 9. Capability / behaviour statements
#     # =========================
#     '(Gemini can OR Claude can) lang:en -is:retweet -is:reply',
#     '(Gemini cannot OR Claude cannot) lang:en -is:retweet -is:reply',
#     '(Gemini does OR Claude does) lang:en -is:retweet -is:reply',

#     # =========================
#     # 📚 10. Real-world outcome / experience
#     # =========================
#     '(Gemini helped me OR Claude helped me) lang:en -is:retweet -is:reply',
#     '(Gemini failed me OR Claude failed me) lang:en -is:retweet -is:reply',
# ]
QUERIES = [

    # =========================
    # 🟢 1. Natural / casual usage (LOW DUPLICATION)
    # =========================
    '(anyone using Gemini lately) lang:en -is:retweet -is:reply',
    '(anyone using Claude lately) lang:en -is:retweet -is:reply',
    '(been using Gemini) lang:en -is:retweet -is:reply',
    '(been using Claude) lang:en -is:retweet -is:reply',
    '(started using Gemini) lang:en -is:retweet -is:reply',
    '(started using Claude) lang:en -is:retweet -is:reply',

    # =========================
    # 🔴 2. Frustration / issues (HIGH SIGNAL)
    # =========================
    '(Gemini is frustrating OR Claude is frustrating) lang:en -is:retweet -is:reply',
    '(Gemini is annoying OR Claude is annoying) lang:en -is:retweet -is:reply',
    '(Gemini not working OR Claude not working) lang:en -is:retweet -is:reply',
    '(Gemini doesnt work OR Claude doesnt work) lang:en -is:retweet -is:reply',

    # =========================
    # 🟡 3. Workflow / productivity (NEW DOMAIN)
    # =========================
    '(using Gemini at work OR using Claude at work) lang:en -is:retweet -is:reply',
    '(Gemini in my workflow OR Claude in my workflow) lang:en -is:retweet -is:reply',
    '(Gemini for my job OR Claude for my job) lang:en -is:retweet -is:reply',

    # =========================
    # 💻 4. Coding / dev context (HIGH QUALITY)
    # =========================
    '(Gemini for programming OR Claude for programming) lang:en -is:retweet -is:reply',
    '(Gemini coding experience OR Claude coding experience) lang:en -is:retweet -is:reply',
    '(Gemini code is OR Claude code is) lang:en -is:retweet -is:reply',

    # =========================
    # ⚖️ 5. Comparison (LOW OVERLAP STYLE)
    # =========================
    '(Gemini vs ChatGPT experience OR Claude vs ChatGPT experience) lang:en -is:retweet -is:reply',
    '(Gemini compared to ChatGPT OR Claude compared to ChatGPT) lang:en -is:retweet -is:reply',

    # =========================
    # ❓ 6. Question-based (VERY UNIQUE DATA)
    # =========================
    '(how good is Gemini OR how good is Claude) lang:en -is:retweet -is:reply',
    '(is Gemini worth it OR is Claude worth it) lang:en -is:retweet -is:reply',
    '(should i switch to Gemini OR should i switch to Claude) lang:en -is:retweet -is:reply',

    # =========================
    # 🗣️ 7. Short casual expressions
    # =========================
    '(love Gemini OR love Claude) lang:en -is:retweet -is:reply',
    '(hate Gemini OR hate Claude) lang:en -is:retweet -is:reply',
    '(Gemini is good OR Claude is good) lang:en -is:retweet -is:reply',

    # =========================
    # 🔵 8. GEMINI BOOST (IMPORTANT FOR YOU)
    # =========================
    '(Gemini AI OR Gemini) (experience OR usage OR thoughts) lang:en -is:retweet -is:reply',
    '(Gemini AI OR Gemini) (problem OR issue OR bug) lang:en -is:retweet -is:reply',
    '(Gemini AI OR Gemini) (for coding OR for work OR for writing) lang:en -is:retweet -is:reply',
]

TARGET_PER_QUERY = 100
HEADERS = {"X-API-Key": API_KEY}

MIN_WORDS = 6
MAX_HASHTAGS = 5
MAX_MENTIONS = 4
MAX_URLS = 1