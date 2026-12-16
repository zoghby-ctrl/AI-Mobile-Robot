"""Generate the narration for the portable tour using local models."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import wave

from .build import WEB


PORTABLE = dict(
 offline=('This copy works offline. You can choose questions or type them and hear the recorded replies.','النُّسْخَة دِي شَغَّالَة مِنْ غِير نِتّ. اِخْتَار سُؤَال، أَوِ اكْتِبْه، وِهَتِسْمَع الرَّدّ.'),
 recognition=('This portable version uses buttons and typing. The separate laptop app uses Whisper for speech recognition.','هِنَا بِنِسْتَخْدِم الْكِتَابَة. نُسْخَة اللَّابْتُوب فِيهَا وِيسْبَر عَشَان تِحَوِّل الصُّوت لِكَلَام مَكْتُوب.'),
 camera_wifi=('The camera has its own wireless network. You can explore this model without connecting to it.','الْكَامِيرَا لِيهَا شَبَكَة خَاصَّة بِيهَا. تِقْدَر تِشُوف النَّمُوذَج هِنَا مِنْ غِير مَا تِتَّصِل بِيهَا.'),
 training=('Pretrained models generated the voices. This file matches your question to answers prepared by the team.','اسْتَخْدِمْنَا نَمَاذِج مُتْدَرَّبَة عَشَان نِجَهَّز الصُّوت. الْبَرْنَامِج بِيِخْتَار الرَّدّ مِنْ إِجَابَات الْفَرِيق.'),
 privacy=('This file keeps the conversation in this tab. It does not use your microphone.','الْمُحَادْثَة بِتِفْضَل هِنَا عَنْدَك. النُّسْخَة دِي مِش بِتِسْتَخْدِم المِيكْرُوفُون.'),
 mic=('The robot design includes a digital microphone beside the camera. The offline presentation uses typed input.','الْمِيكْرُوفُون جَنْب الْكَامِيرَا. فِي الْعَرْض دَه هَنِسْتَخْدِم الْكِتَابَة.'),
 serial=('The separate laptop demo can send face states to the display over USB. This file runs by itself.','نُسْخَة اللَّابْتُوب تِقْدَر تِبْعَت تَعْبِيرَات الْوِشّ لِلشَّاشَة. الْمَلَفّ دَه شَغَّال لِوَحْدُه.'),
 overview=('Welcome to Egyptian Chinese University. I’m our team’s mobile robot. Choose Move your hand to see me wave, or open Parts to explore what’s inside.','أَهْلًا بِيكُمْ فِي الْجَامْعَة الْمَصْرِيَّة الصِّينِيَّة. أَنَا رُوبُوت الْفَرِيق. اِخْتَار حَرَّك إِيدَك عَشَان أَسَلِّم عَلِيكُمْ.'),
)

SPOKEN = {
    "inside": "دِي مُحَاكَاة لِلرُّوبُوت بِتَاعْنَا فِي الْجَامْعَة الْمَصْرِيَّة الصِّينِيَّة. تَعَالُوا نِشُوفُه مِنْ جُوَّه.",
    "oled": "الشَّاشَة دِي بِتِعْرَض سِتّ تَعْبِيرَات مُخْتَلِفَة. بُصُّوا عَلَى الْعِينِين وِهُمَّا بِيِرْمِشُوا.",
    "camera": "فُوق الْعِينِين فِيه عَدَسَة. الشَّرِيط الْبُرْتُقَالِي بِيْوَصَّلْهَا بِبُورْدَة الْكَامِيرَا جُوَّه الرَّاس.",
    "mic": "جَنْب الْعَدَسَة فِيه مِيكْرُوفُون صُغَيَّر. دَه اللِّي بِيِلْقَط صُوتَك وِإِنْتَ بِتِتْكَلِّم.",
    "main": "دِي بُورْدَة التَّحَكُّم الرَّئِيسِيَّة. بِتِقْرَا الْحَسَّاسَات وِبِتِتْحَكَّم فِي الشَّاشَة وِحَرَكَة الرُّوبُوت.",
    "pan": "الْمُوتُور دَه بِيِلِفّ الرَّاس يِمِين وِشِمَال.",
    "tilt": "وِالتَّانِي بِيْخَلِّي الرَّاس تِتْحَرَّك لِفُوق وِلِتَحْت.",
    "left": "السِّيرْفُو دَه بِيْحَرَّك الدِّرَاع الشِّمَال عَشَان الرُّوبُوت يِسَلِّم عَلِيكُمْ.",
    "right": "وِدَه السِّيرْفُو الرَّابِع. بِيْحَرَّك الدِّرَاع الْيِمِين لِوَحْدُه.",
    "amp": "مُكَبِّر الصُّوت بِيَاخُد الْإِشَارَة مِنَ اللَّابْتُوب وِبِيِبْعَتْهَا لِلسَّمَّاعَة.",
    "speaker": "السَّمَّاعَة وَرَا الشَّبَكَة الْبُرْتُقَالِي اللِّي فِي صَدْر الرُّوبُوت.",
    "sonar": "الْحَسَّاس اللِّي قُدَّام بِيِبْعَت مَوْجَة صُوتِيَّة. مِنْ وَقْت رُجُوعْهَا بِنِعْرَف الْمَسَافَة.",
    "pack": "الْبَطَّارِيَّة تَحْت، بَيْن الدُّورِين. وِفِيه حِزَامِين بِيْثَبِّتُوهَا فِي مَكَانْهَا.",
    "big": "الْمُحَوِّل الْكِبِير مُخَصَّص لِلْأَرْبَع مُوتُورَات بِتُوع الرَّاس وِالدِّرَاعِين.",
    "small": "الْمُحَوِّل الصُّغَيَّر بِيْغَذِّي حَسَّاس الْمَسَافَة وِمُكَبِّر الصُّوت.",
    "cables": "دِي مَسَارَات الْأَسْلَاك الْمُقْتَرَحَة. هَنِجَرَّبْهَا عَمَلِي عَشَان نِتْأَكَّد إِنّ الْحَرَكَة تِفْضَل سَهْلَة.",
    "drive": "الْعَجَل بِيِتْحَرَّك فِي الْمُحَاكَاة بَسّ. فِي التَّجْرِبَة الْعَمَلِيَّة هَنِسِيب مُوتُورَات الْعَجَل مَفْصُولَة.",
    "explode": "وِدِلْوَقْتِي شَايْفِين كُلّ جُزْء فِي مَكَانُه. الْخَطْوَة الْجَايَّة نِرَكِّب الْقِطَع وِنِجَرَّبْهَا عَلَى الطَّبِيعَة.",
}


def egyptian_renderer(home):
    import numpy as np
    import soundfile as sf
    import torch
    from .render_egyptian import load_model

    model, voice, pronounce = load_model(home)

    def render(script, path):
        parts = []
        for sentence in re.split(r"(?<=[.!؟]) +", script):
            ipa = pronounce(sentence)
            with torch.inference_mode():
                y = model(ipa, voice[len(ipa)-1], speed=1.02).cpu().numpy().reshape(-1)
            if (not np.isfinite(y).all() or len(y) < 4200 or np.abs(y).max() < .02
                    or np.mean(np.diff(np.signbit(y))) > .32):
                raise ValueError(f"Invalid speech in {path.name}")
            parts.extend((y, np.zeros(4600)))
        samples = np.concatenate(parts)
        sf.write(path, .88 * samples / np.max(np.abs(samples)), 24000, subtype="PCM_16")

    return render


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
    captions = {key: [en, re.sub("[\u064b-\u065f\u0670]", "", ar)] for key, (en, ar) in PORTABLE.items()}
    (args.clips / "extra.json").write_text(json.dumps(captions, ensure_ascii=False), encoding="utf8")

    arabic = args.lang == "ar"
    scripts = {"tour-" + p["id"]: SPOKEN[p["id"]] if arabic else spoken_english(p["en"]) for p in parts}
    scripts.update({key: value[int(arabic)] for key, value in PORTABLE.items()})
    render = None
    for key, text in scripts.items():
        path = destination / f"{args.lang}-{key}.wav"
        if not path.is_file():
            if render is None:
                render = (egyptian_renderer if arabic else english_renderer)(home)
            temp = path.with_suffix(".tmp.wav")
            render(text, temp)
            temp.replace(path)
        with wave.open(str(path), "rb") as wav:
            if wav.getparams()[:3] != (1, 2, 24000) or wav.getnframes() < 4200:
                raise ValueError(f"Invalid clip {path.name}")
    print(f"Verified {len(scripts)} {args.lang} recordings.")


if __name__ == "__main__":
    main()
