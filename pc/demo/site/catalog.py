"""Build-time, public presentation content. No chat logs, mic input or user files."""
from pc.demo.voice import PROMPTS
from pc.robot_voice.knowledge import ARABIC, FACTS, UNKNOWN, CLARIFY, AR_UNKNOWN, AR_CLARIFY, ACTION_PHRASES
from pc.robot_voice.search import EXACT
from pc.intent.parser import classify, _COMMAND_PHRASES

EN = {key: fact.answer for key, fact in FACTS.items()}
AR = {key: fact[1] for key, fact in ARABIC.items()}
for ar, en in ACTION_PHRASES:
    for phrase, table in ((ar, AR), (en, EN)):
        result = classify(phrase)
        key = next(iter(result["args"].values()), "stop")
        table[key] = result["reply"]
AR.update(unknown=AR_UNKNOWN, clarify=AR_CLARIFY)
EN.update(unknown=UNKNOWN, clarify=CLARIFY)

# Differentiate the hosted simulator from the laptop's offline pipeline.
PUBLIC_EN = dict(EN,
    overview="Welcome to Egyptian Chinese University. I’m our team’s AI mobile robot. I can answer questions in English and Egyptian Arabic. Try saying, Move your hand, and watch my arm in the simulator.",
    recognition="The microphone listens until you pause. Cloudflare runs Whisper to turn your speech into text. Your browser then chooses an answer.",
    offline="This website needs an internet connection. Our laptop version can recognize speech, find answers and speak completely offline.",
    training="We use pretrained models. On this site, Whisper transcribes speech. The browser matches your question with answers our team prepared. The offline version also uses Mini L M for English questions.",
    voice="I use Kokoro Heart for English and KemeTone for Egyptian Arabic. Both voices are neural, with replies prepared ahead of time.",
    privacy="When you use the microphone, the site sends short audio clips to Cloudflare for transcription. Your chat stays in this browser tab.",
    camera_wifi="The camera board creates a local network for video. This website still needs an internet connection.",
    encoder="Our offline app uses Mini L M to match English questions by meaning. The web demo uses prepared phrases and keywords.",
    architecture="Your browser runs the simulator and the three dimensional preview. The physical controller manages the real display and sensors.",
)
PUBLIC_AR = dict(AR,
    overview="أهلاً بيكم في الجامعة المصرية الصينية. أنا الروبوت المتحرّك بتاع الفريق. أقدر أجاوب بالمصري والإنجليزي. جرّب تقول حرك يدك، وشوف الحركة في المحاكي.",
    recognition="لما تسكت، الموقع بيبعت الصوت لكلاود فلير. ويسبر بيحوّل صوتك لنص، والمتصفّح بيختار الرد.",
    offline="الموقع محتاج إنترنت. نسخة اللابتوب تقدر تشتغل من غير نت.",
    training="استخدمنا نماذج متدرّبة قبل كده. ويسبر بيحوّل الصوت لنص، والمتصفّح بيختار إجابة من ردود الفريق.",
    voice="صوتي بالمصري من كيمي تون، وبالإنجليزي من كوكورو. الاتنين بيستخدموا شبكات عصبية.",
    privacy="الموقع بيبعت الصوت لكلاود فلير عشان يتحوّل لنص. المحادثة بتفضل في الصفحة عندك.",
)


def public_data():
    commands = {}
    for phrase in sorted(_COMMAND_PHRASES):
        result = classify(phrase)
        if result["kind"] == "command":
            commands[phrase] = [result["action"], result["args"]]
    return dict(prompts=PROMPTS, commands=commands, exact=EXACT,
                arabic={key: value[0] for key, value in ARABIC.items()},
                en=PUBLIC_EN, ar=PUBLIC_AR)
