"""Short, source-backed answers for the presentation. Never read a question as evidence."""

from typing import NamedTuple

from pc.intent.parser import classify

from .presentation import CARDS


class Fact(NamedTuple):
    source: str
    answer: str
    prompts: tuple[str, ...]


UNKNOWN = "I don’t have a verified answer for that yet."
CLARIFY = "Could you ask about one part of the robot at a time?"
VOICE = "pc/robot_voice/README.md"
BOARD = "firmware/main-controller/README.md"
DEMO = "pc/demo/README.md"
PRINT = "mechanical/README.md"
FACTS = {
    "overview": Fact(
        DEMO,
        "Welcome to Egyptian Chinese University. I’m our team’s AI mobile robot. Say something and watch me turn your voice into text, find an answer on this laptop, and speak it back. My expressions and gestures run in a simulator, so you can try them right now.",
        ("Present the project", "Start the presentation", "Give us a demo", "What is this project about?", "Explain the project"),
    ),
    "training": Fact(
        VOICE,
        "We use pretrained models. Whisper converts speech to text, and Mini L M matches English questions to examples. Our team wrote and tested the answers and commands without retraining those models.",
        ("Did you train the AI?", "How were you trained?", "Were the models retrained?", "Where is the AI?", "How do you use AI?"),
    ),
    "colors": Fact(
        DEMO,
        "The 37 piece design uses 27 black parts, five white parts and five orange accents. The dark frame makes the white panels and orange accents stand out.",
        ("What colors are you?", "Why these colors?", "What colour is the robot?", "How many orange parts are there?"),
    ),
    "identity": Fact(
        "README.md",
        CARDS[0][1],
        (
            "Who built you?",
            "Which university is this project from?",
            "Introduce yourself", "Hello", "Hi", "Hello robot", "What is your name?",
        ),
    ),
    "capabilities": Fact(
        DEMO,
        CARDS[1][1],
        (
            "What can this robot do?",
            "What can the robot do?",
            "Which actions does the simulator support?",
            "What are your capabilities?",
        ),
    ),
    "recognition": Fact(
        VOICE,
        CARDS[2][1],
        (
            "Does speech processing happen locally?",
            "What turns spoken words into written sentences?",
            "How is my voice converted to text?",
            "How does speech recognition work?",
            "How long does the microphone record?",
            "What is Whisper used for?",
        ),
    ),
    "offline": Fact(
        VOICE,
        CARDS[3][1],
        (
            "Could I speak to you if I disconnect the router?",
            "Does this demo work in airplane mode?",
            "Can I talk to the robot if the network is down?",
            "Do you need internet access?",
            "Can the voice assistant run offline?",
            "Do you depend on the cloud?",
        ),
    ),
    "watchdog": Fact(
        "docs/software-release/README.md",
        CARDS[4][1],
        (
            "Will the wheels stop if the computer loses contact?",
            "If the robot stops receiving messages will it keep moving?",
            "How fast do the wheels stop after losing heartbeat?",
            "What if communication cuts out?",
            "What does the watchdog do?",
            "How does the simulator handle a lost link?",
        ),
    ),
    "mobility": Fact(
        "firmware/README.md",
        CARDS[5][1],
        (
            "Are the motors really turning or is that virtual?",
            "Is it self driving?",
            "Could you roll across the floor in front of us?",
            "Can the real robot drive around?",
            "Are the wheel motors connected?",
            "Is movement real or simulated?",
            "Can the robot navigate the room?",
        ),
    ),
    "answers": Fact(
        VOICE,
        CARDS[6][1],
        (
            "What if I ask a question outside your knowledge?",
            "How do you answer questions?",
            "How do you avoid making things up?",
            "How does the assistant prevent hallucinations?",
            "What is the AI doing?",
            "Do you use ChatGPT to generate your answers?",
        ),
    ),
    "simulation": Fact(
        DEMO,
        CARDS[7][1],
        (
            "Why simulate instead of driving the robot?",
            "What is the benefit of simulation?",
        ),
    ),
    "boards": Fact(
        "firmware/README.md",
        "Two boards split the work. The E S P 32 controller handles the face, sensors and microphone. A separate E S P 32 camera board handles video.",
        (
            "What computer is on the robot?",
            "How is the load shared between the main chip and the video board?",
            "Why use two microcontrollers?",
            "Which boards are used?",
            "What does each ESP32 do?",
            "How many controllers are there?",
            "What hardware runs the robot?",
        ),
    ),
    "distance": Fact(
        BOARD,
        "The controller uses an H C S R zero four ultrasonic sensor to measure distance. Measuring distance alone doesn’t demonstrate autonomous obstacle avoidance.",
        (
            "What keeps the robot from bumping into a wall?",
            "How do you detect obstacles?",
            "Which distance sensor do you use?",
            "How do you measure range?",
            "Can you avoid collisions?",
            "Do you use lidar?",
        ),
    ),
    "mic": Fact(
        BOARD,
        "The web demo uses the microphone you choose in the browser. The separate controller demo uses an I N M P four four one digital microphone over USB.",
        (
            "Which microphone do you use?",
            "Where does audio input come from?",
            "How does microphone audio reach the laptop?",
        ),
    ),
    "display": Fact(
        BOARD,
        "The eyes appear on a 128 by 64 pixel O L E D display. The controller supports both S P I and I squared C.",
        (
            "What display shows the eyes?",
            "What screen resolution do you use for the face?",
            "How are the eyes displayed?",
            "Which OLED interface do you support?",
        ),
    ),
    "serial": Fact(
        DEMO,
        "The browser sends a single byte over USB for each face state, like listening or speaking. That link doesn’t send the conversation or move the wheels.",
        (
            "How does the web page send instructions to the eyes?",
            "What goes over the browser serial connection?",
            "How does the browser control the face?",
            "Can the browser drive the wheels through USB?",
        ),
    ),
    "camera": Fact(
        "START-HERE.md",
        "I use a separate E S P 32 camera board. It streams video over its own local Wi-Fi network. My voice assistant doesn’t use that video to identify people.",
        (
            "Can the camera tell two people apart?",
            "Can you recognize my face?",
            "Can the robot see me?",
            "What does the camera do?",
            "Camera", "The camera", "Your camera", "Camera module", "Robot camera",
            "What camera do you use?", "Which camera do you use?", "What is your camera?",
            "How does your camera work?", "How does the camera work?", "What does your camera do?",
            "Tell me about the camera", "Tell me about your camera", "Explain the camera",
            "What is the camera for?", "What is the camera used for?", "What can the camera do?",
            "Do you have a camera?", "Can you see me?", "ESP32 CAM", "Camera function",
            "Where is the camera?", "Show me the camera", "Where is your camera?",
            "What type of camera do you use?", "What kind of camera do you use?",
            "How does the robot see?", "What's the camera for?", "What is the camera?",
            "Can you tell me about the camera?", "What about the camera?", "How is video handled?",
        ),
    ),
    "pieces": Fact(
        PRINT,
        "The black, orange and white set has 37 pieces from 22 designs. The original printing quote counted 55 pieces, including extra copies.",
        (
            "How many parts do you print?",
            "How many STL files are in the chassis?",
            "Why are there more pieces than files?",
        ),
    ),
    "print": Fact(
        PRINT,
        "The original 55 piece quote estimates about 556 grams of material and 49 hours of printing. Actual results depend on the printer and settings.",
        (
            "How much filament is needed?",
            "How long does the body take to print?",
            "How many hours of 3D printing?",
            "How much printing material is required?",
        ),
    ),
    "voice": Fact(
        VOICE,
        "The demo uses Kokoro Heart for English. Its Egyptian Arabic voice uses KemeTone when installed, with Microsoft Hoda as the fallback.",
        (
            "How does written text turn into sound?",
            "How do you generate speech?",
            "Where does your voice come from?",
            "Which text to speech model is used?",
            "What languages do you speak?",
            "How does the robot talk?",
        ),
    ),
    "privacy": Fact(
        VOICE,
        "In this offline mode, audio stays in memory on the laptop. The transcript is visible on screen until you clear it.",
        (
            "Will you remember our conversation later?",
            "Does the system retain anything I say?",
            "Who can access the audio after I speak?",
            "Do you save the recordings?",
            "Where is my voice data stored?",
            "Is audio sent to the cloud?",
            "How do you protect my privacy?",
        ),
    ),
    "ambiguity": Fact(
        "docs/software-release/README.md",
        "The demo asks for clarification when a movement request is unclear. It doesn’t send a movement command in that case.",
        (
            "What if my command is ambiguous?",
            "How do you handle unclear instructions?",
            "What if you misunderstand a movement request?",
        ),
    ),
    "port": Fact(
        "START-HERE.md",
        "Only one program can use the controller’s serial port at a time. Disconnect the browser from the board before starting the microphone demo.",
        (
            "Can the browser and microphone share USB?",
            "Why is the serial port busy?",
            "Can I run the voice app and browser on the same port?",
        ),
    ),
    "architecture": Fact(
        DEMO,
        "The laptop runs the simulator and the three dimensional preview. The controller on the robot handles the physical display and sensors.",
        (
            "Which tasks are performed on the laptop?",
            "What runs on the PC versus the robot?",
            "How is the system architecture organized?",
            "Does the AI run on the microcontroller?",
            "Why do you need a laptop?",
        ),
    ),
    "expressions": Fact(
        "docs/software-release/expressions.svg",
        "There are six expressions. Idle, happy, thinking, confused, alert and sad. The idle face also blinks.",
        (
            "How many facial expressions can you show?",
            "Which emotions do the eyes display?",
            "Can the robot blink?",
        ),
    ),
    "speaker": Fact(
        PRINT,
        "The current design calls for a square speaker, 53 millimeters across and 25 millimeters deep. Older drawings show a round speaker.",
        ("What size is your speaker?", "Why do some drawings show a round speaker?"),
    ),
    "wheels": Fact(
        "README.md",
        "The design has four wheels. For this demonstration, only the virtual wheels move.",
        ("How many wheels does it have?", "Is this a four wheeled design?"),
    ),
    "encoder": Fact(
        VOICE,
        "A small language model called Mini L M runs on the laptop. It matches questions by meaning, even when you use different words.",
        (
            "What language model is behind your search?",
            "What model powers the offline search?",
            "Which AI model are you using?",
            "Where does the neural network run?",
        ),
    ),
    "camera_wifi": Fact(
        "firmware/Board-sketches/RobotCamera/RobotCamera.ino",
        "The camera creates its own local Wi-Fi network for video. It doesn't need the college network. The voice demo can run with Wi-Fi switched off.",
        ("Does the camera need wifi?", "Can I see the video without campus internet?"),
    ),
}

# MiniLM here is English-only. Arabic uses explicit project terms instead.
AR_UNKNOWN = "المعلومة دي لسه مش مؤكدة عندي، ومش هخمن."
AR_CLARIFY = "ممكن تسألني عن جزء واحد من الروبوت في كل مرة؟"
ARABIC = {
    "overview": (
        "قدم المشروع|ابدا العرض|اشرح المشروع|فكره المشروع|المشروع عن ايه",
        "أهلاً بيكم في الجامعة المصرية الصينية. أنا الروبوت المتحرّك بتاع الفريق. لما تكلّمني، اللابتوب بيحوّل صوتك لكلام مكتوب، ويدوّر على إجابة من ملاحظاتنا، وبعدين هتسمع ردّي. جرّب تقول حرك يدك، وشوف الحركة في المحاكي.",
    ),
    "training": (
        "اتدربت|دربتوا|الذكاء الاصطناعي|تدريب الموديل",
        "استخدمنا نماذج متدرّبة قبل كده. ويسبر بيحوّل الصوت لنص، وميني إل إم بيطابق الأسئلة الإنجليزي. الفريق كتب واختبر الأوامر والإجابات من غير ما يعيد تدريب النماذج.",
    ),
    "colors": (
        "الوانك|الوان الروبوت|لونك|الوان التصميم",
        "التصميم فيه سبعة وتلاتين قطعة. سبعة وعشرين بالأسود، وخمسة بالأبيض، وخمسة بالبرتقالي.",
    ),
    "simulation": (
        "ليه محاكي|ليه المحاكي|ليه بنستخدم محاكي|ليه بنستخدم المحاكي|ليه المحاكاه",
        "المحاكي بيسمح لنا نكرّر نفس التجربة ونقيس النتيجة. مثلاً نقدر نفصل الاتصال ونشوف العجل هيقف بعد قد إيه.",
    ),
    "boards": (
        "البوردات|كام بورده|المتحكمات",
        "عندنا بوردتين. واحدة مسؤولة عن الوش والحساسات والميكروفون، والتانية بتشغّل كاميرا الفيديو.",
    ),
    "display": (
        "الشاشه|العيون|العينين",
        "العيون بتظهر على شاشة أوليد، مقاسها مية تمانية وعشرين في أربعة وستين بكسل.",
    ),
    "pieces": (
        "كام قطعه|كم قطعه|عدد القطع|القطع المطبوعه",
        "طقم الألوان الجديد فيه سبعة وتلاتين قطعة من اتنين وعشرين تصميم. عرض السعر القديم كان لخمسة وخمسين قطعة.",
    ),
    "mic": (
        "الميكروفون|المايك",
        "في صفحة العرض بستخدم الميكروفون اللي بتختاره في المتصفح. وفيه برنامج منفصل لميكروفون الروبوت المتوصل باللابتوب.",
    ),
    "identity": (
        "انت مين|ازيك|اهلا|السلام عليكم|اسمك ايه|جامعه ايه|اسم الجامعه|عرف نفسك|مين عملك",
        "أنا روبوت مشروع طلبة الجامعة المصرية الصينية.",
    ),
    "capabilities": (
        "بتعمل ايه|بتعرف تعمل ايه|المحاكي بيوضح ايه|المحاكي بيعمل ايه",
        "أقدر أقدّم المشروع وأجاوب بالمصري والإنجليزي. جرّب تقول حرك يدك، أو اختار تعبير من تعبيرات وشي الستة في المحاكي.",
    ),
    "recognition": (
        "بتفهم كلامي|بتفهم الصوت|بتفهمني|تحويل الصوت لنص|ويسبر",
        "اللابتوب بيستخدم ويسبر عشان يحوّل صوتك لنص. في المحادثة، اتكلم لحد تمن ثواني في كل مرة.",
    ),
    "offline": (
        "انترنت|الانترنت|النت|واي فاي|نت|اونلاين",
        "المساعد الصوتي بيشتغل على اللابتوب من غير إنترنت.",
    ),
    "watchdog": (
        "النبض|الاتصال قطع|الاتصال فصل|الاتصال اتقطع|قطع الاتصال",
        "لو النبض انقطع، العجل في المحاكي بيقف بعد حوالي ثانية.",
    ),
    "mobility": (
        "بتتحرك|بتمشي|المواتير|العجل الحقيقي",
        "مواتير العجل مفصولة في العرض ده. الحركة اللي بتشوفها في المحاكي بس.",
    ),
    "distance": (
        "المسافه|العوائق|عقبه|المسافات",
        "المشروع بيستخدم حساس موجات فوق صوتية لقياس المسافة. ده لوحده مش معناه إن الروبوت بيتفادى العوائق.",
    ),
    "voice": (
        "بتتكلم|صوتك|اللغات|لغه",
        "بستخدم كوكورو للإنجليزي، وكيمي تون للمصري لو موجود، وصوت هدى احتياطي.",
    ),
    "camera": (
        "الكاميرا|كاميرا|كامرا|الكامرا|الكاميره|كاميره|بتشوفني|بتشوف ازاي",
        "عندي بوردة إي إس بي اتنين وتلاتين كام. بتبث فيديو على شبكة واي فاي خاصة بيها. المساعد الصوتي مش بيستخدم الفيديو عشان يتعرّف على الناس.",
    ),
    "camera_wifi": (
        "شبكه الكاميرا",
        "الكاميرا بتعمل شبكة واي فاي محلية خاصة بيها، ومش محتاجة إنترنت الجامعة.",
    ),
    "privacy": (
        "بتسجل صوتي|بتخزن صوتي|خصوصيه",
        "الصوت بيتعالج في ذاكرة اللابتوب، والكلام المكتوب بيظهر على الشاشة.",
    ),
    "answers": (
        "بتجاوب|بترد ازاي|بتخمن",
        "بدور على أقرب إجابة موثقة من المشروع. لو مش متأكد بقول كده.",
    ),
    "expressions": (
        "تعبيرات|مشاعر|تعبير|تعبيراتك",
        "عندي ست تعبيرات للوجه، وبغمض عيني وأفتحها وأنا مستني.",
    ),
    "wheels": (
        "كام عجله|عدد العجلات",
        "التصميم فيه أربع عجلات. في العرض ده الحركة في المحاكي بس.",
    ),
}
# Include short simulator acknowledgments in the same local speech cache.
ACTION_PHRASES = (
    ("حرك يدك", "Move your hand"), ("ابتسم", "Smile"),
    ("سلم علينا", "Say hello"), ("فكر", "Think"),
    ("استغرب", "Look confused"), ("انتبه", "Be alert"),
    ("ازعل", "Look sad"), ("ارجع لطبيعتك", "Reset your face"),
    ("قف", "Stop"),
)
SPOKEN = frozenset(
    [
        UNKNOWN,
        CLARIFY,
        AR_UNKNOWN,
        AR_CLARIFY,
        *(classify(phrase)["reply"] for pair in ACTION_PHRASES for phrase in pair),
        *(fact.answer for fact in FACTS.values()),
        *(reply for _, reply in ARABIC.values()),
    ]
)
