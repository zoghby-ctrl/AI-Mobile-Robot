"""Prepared English answers for the offline voice demo."""

CARDS = (
    (
        "Who are you?",
        "Hi! I’m the student robot from Egyptian Chinese University. Want to see what I can do?",
    ),
    (
        "What can you do?",
        "I can present our project, answer questions in English and Egyptian Arabic, and show six expressions. Try saying, Move your hand!",
    ),
    (
        "How do you understand speech?",
        "In hands-free mode you can speak for up to eight seconds at a time. A program called Whisper turns that audio into text, right here on the laptop.",
    ),
    (
        "Can you work without Wi-Fi?",
        "Yes. The laptop can recognize speech, answer questions, and speak out loud without an internet connection.",
    ),
    (
        "What happens if the connection drops?",
        "Watch what happens when the connection drops. After about a second, the simulated wheels stop.",
    ),
    (
        "Can you move in real life?",
        "The wheels you see moving on screen are simulated. The physical wheel motors are disconnected for this demonstration.",
    ),
    (
        "How do you answer questions?",
        "I compare your question with examples from our project notes. I only speak a prepared answer, and I say when I can’t find a good match.",
    ),
    (
        "Why use a simulator?",
        "A simulator lets us repeat the same test and check what happens. For example, we can interrupt the connection and measure how quickly the wheels stop.",
    ),
)


def lookup(question: str):
    key = " ".join(question.lower().split()).rstrip("?.!")
    for number, (prompt, answer) in enumerate(CARDS, 1):
        if key in (str(number), prompt.lower().rstrip("?")):
            return answer
    return None
