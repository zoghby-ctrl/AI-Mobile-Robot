"""Generate the narration for the portable tour using local models."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import wave

from .build import WEB, clip
from .catalog import PUBLIC_AR


PORTABLE = dict(
 offline=('This copy works offline. You can choose questions or type them and hear the recorded replies.','النسخة دي شغالة من غير نت. اختار سؤال، أو اكتبه، وهتسمع الرد.'),
 recognition=('This portable version uses buttons and typing. The separate laptop app uses Whisper for speech recognition.','هنا بنستخدم الكتابة. نسخة اللابتوب فيها ويسبر عشان تحول الصوت لكلام مكتوب.'),
 camera_wifi=('The camera has its own wireless network. You can explore this model without connecting to it.','الكاميرا ليها شبكة خاصة بيها. تقدر تشوف النموذج هنا من غير ما تتصل بيها.'),
 training=('Pretrained models generated the voices. This file matches your question to answers prepared by the team.','استخدمنا نماذج متدربة عشان نجهز الصوت. البرنامج بيختار الرد من إجابات الفريق.'),
 privacy=('This file keeps the conversation in this tab. It does not use your microphone.','المحادثة بتفضل هنا عندك. النسخة دي مش بتستخدم الميكروفون.'),
 mic=('The robot design includes a digital microphone beside the camera. The offline presentation uses typed input.','الميكروفون جنب الكاميرا. في العرض ده هنستخدم الكتابة.'),
 overview=('Welcome to Egyptian Chinese University. I’m our team’s mobile robot. Choose Move your hand to see me wave, or open Parts to explore what’s inside.',PUBLIC_AR["overview"]),
)

SPOKEN = (
    "inside", "oled", "camera", "mic", "main", "pan", "tilt", "left", "right",
    "amp", "speaker", "sonar", "pack", "big", "small", "cables", "drive", "explode",
)


def english_renderer(home):
    from pc.robot_voice.speech import synthesize_wav

    def render(script, path):
        path.write_bytes(synthesize_wav(script, home))

    return render


def spoken_english(text):
    return (text.replace("ESP32", "E S P thirty two").replace("OLED", "O L E D")
            .replace("128 × 64", "128 by 64").replace(" mm", " millimeter").replace("5 V", "five volt"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", type=Path)
    parser.add_argument("lang", choices=("en", "ar"))
    args = parser.parse_args()
    home = Path(os.environ["ECU_VOICE_HOME"])
    destination = args.clips / "speech"
    destination.mkdir(exist_ok=True, parents=True)
    data = subprocess.check_output(
        ["node", "--input-type=module", "-e",
         "import {parts} from './hardware.mjs'; console.log(JSON.stringify(parts))"],
        cwd=WEB, encoding="utf8")
    parts = json.loads(data)
    if [part["id"] for part in parts] != list(SPOKEN):
        raise ValueError("Synchronize tour narration with hardware.mjs")
    (args.clips / "parts.json").write_text(data, encoding="utf8")
    captions = dict(PORTABLE)
    (args.clips / "extra.json").write_text(json.dumps(captions, ensure_ascii=False), encoding="utf8")

    arabic = args.lang == "ar"
    scripts = {"tour-" + p["id"]: p["ar"] if arabic else spoken_english(p["en"]) for p in parts}
    scripts.update({key: value[int(arabic)] for key, value in PORTABLE.items()})
    render = None
    for key, text in scripts.items():
        path = destination / f"{args.lang}-{key}.wav"
        if arabic:
            # Replace older voices with the reviewed recording, even on rebuild.
            path.write_bytes(clip("ar", text))
        elif not path.is_file():
            if render is None:
                render = english_renderer(home)
            temp = path.with_suffix(".tmp.wav")
            render(text, temp)
            temp.replace(path)
        with wave.open(str(path), "rb") as wav:
            if wav.getparams()[:3] != (1, 2, 24000) or wav.getnframes() < 4200:
                raise ValueError(f"Invalid clip {path.name}")
    print(f"Verified {len(scripts)} {args.lang} recordings.")


if __name__ == "__main__":
    main()
