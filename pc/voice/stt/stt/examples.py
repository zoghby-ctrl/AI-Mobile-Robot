# Egyptian Arabic example commands and questions, stored as text only.
# The fixture generator makes a synthetic WAV for each file name below,
# and the fake backend returns the matching sentence for it.
# No real voices are stored in the repo.

EXAMPLES = [
    ("go_forward.wav",   "امشي لقدام",              "move forward"),
    ("go_back.wav",      "ارجع لورا",               "move backward"),
    ("turn_right.wav",   "لف يمين",                 "turn right"),
    ("turn_left.wav",    "لف شمال",                 "turn left"),
    ("stop.wav",         "اقف",                     "stop"),
    ("go_kitchen.wav",   "روح المطبخ",              "go to the kitchen"),
    ("come_here.wav",    "تعالى هنا",               "come here"),
    ("simulator_question.wav", "المحاكي بيوضح إيه؟", "what does the simulator demonstrate?"),
    ("slow_down.wav",    "هدي السرعة شوية",         "slow down a bit"),
]

FAKE_RESPONSES = {name: text for name, text, _ in EXAMPLES}
