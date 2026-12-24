"""Pre-render fixed replies with an offline KemeTone checkout. No microphone files."""
import hashlib
import os
from pathlib import Path
import re
import sys

from .catalog import AR, PUBLIC_AR

# Egyptian pronunciation guide. Captions stay easy to read.
PRONUNCIATION = {
    "wave": "حَاضِر، هَحَرَّك إِيدِي.",
    "happy": "تَمَام، هَبْتِسِم.",
    "greeting": "أَهْلًا وِسَهْلًا بِيكُمْ!",
    "thinking": "خَلِّينِي أَفَكَّر شُوَيَّة.",
    "confused": "إِيه دَه؟ أَنَا مُسْتَغْرَب!",
    "alert": "مِرَكِّز مَعَاك.",
    "sad": "أَنَا زَعْلَان دِلْوَقْتِي.",
    "idle": "رِجِعْت لِطَبِيعْتِي.",
    "stop": "تَمَام، هَقَف دِلْوَقْتِي.",
    "identity": "أَنَا رُوبُوت مَشْرُوع طَلَبَة الْجَامْعَة الْمَصْرِيَّة الصِّينِيَّة.",
    "colors": "التَّصْمِيم فِيه سَبْعَة وِتَلَاتِين قِطْعَة. سَبْعَة وِعِشْرِين بِالْأَسْوَد، وِخَمْسَة بِالْأَبْيَض، وِخَمْسَة بِالْبُرْتُقَالِي.",
    "camera": "عَنْدِي بُورْدَة إِي إِس بِي اِتْنِين وِتَلَاتِين كَام. بِتْبُثّ فِيدْيُو عَلَى شَبَكَة وَاي فَاي خَاصَّة بِيهَا. الْمُسَاعِد الصَّوْتِي مِش بِيِسْتَخْدِم الْفِيدْيُو عَشَان يِتْعَرَّف عَلَى النَّاس.",
    "answers": "بَدَوَّر عَلَى أَقْرَب إِجَابَة مُوَثَّقَة مِن الْمَشْرُوع. لَو مِش مِتْأَكِّد بَقُول كِدَه.",
    "watchdog": "لَو النَّبْض اِنْقَطَع، الْعَجَل فِي الْمُحَاكِي بِيْقَف بَعْد حَوَالِي ثَانْيَة.",
    "unknown": "الْمَعْلُومَة دِي لِسَّه مِش مُؤَكَّدَة عَنْدِي، وِمِش هَخَمَّن.",
    "clarify": "مُمْكِن تِسْأَلْنِي عَنْ جُزْء وَاحِد مِن الرُّوبُوت فِي كُلّ مَرَّة؟",
    "wheels": "التَّصْمِيم فِيه أَرْبَع عَجَلَات. فِي الْعَرْض دَه الْحَرَكَة فِي الْمُحَاكِي بَسّ.",
    "capabilities": "أَقْدَر أَقَدِّم الْمَشْرُوع وِأَجَاوِب بِالْمَصْرِي وِالْإِنْجِلِيزِي. جَرَّب تِقُول حَرَّك إِيدَك، أَو اِخْتَار تَعْبِير مِن تَعْبِيرَات وِشِّي السِّتَّة فِي الْمُحَاكِي.",
}
WEB = {
    "overview": "أَهْلًا بِيكُمْ فِي الْجَامْعَة الْمَصْرِيَّة الصِّينِيَّة. أَنَا الرُّوبُوت الْمُتَحَرِّك بِتَاع الْفَرِيق. أَقْدَر أَجَاوِب بِالْمَصْرِي وِالْإِنْجِلِيزِي. جَرَّب تِقُول حَرَّك إِيدَك، وِشُوف الْحَرَكَة فِي الْمُحَاكِي.",
    "recognition": "لَمَّا تِسْكُت، الْمَوْقَع بِيِبْعَت الصُّوت لِكْلَاوْد فْلِير. وِيسْبَر بِيْحَوِّل صُوتَك لِنَصّ، وِالْمُتَصَفِّح بِيِخْتَار الرَّدّ.",
    "offline": "الْمَوْقَع مِحْتَاج إِنْتَرْنِت. نُسْخَة اللَّابْتُوب تِقْدَر تِشْتَغَل مِن غِير نِت.",
    "voice": "صُوتِي بِالْمَصْرِي مِن كِيمِي تُون، وِالْإِنْجِلِيزِي مِن كُوكُورُو. الْإِتْنِين بِيِسْتَخْدِمُوا شَبَكَات عَصَبِيَّة.",
}


def load_model(home):
    """Load the pinned CPU voice shared by the website and portable tour."""
    checkout = home / "kemetone"
    sys.path.insert(0, str(checkout))
    import torch
    from kokoro import KModel
    from kemetone import EgyptianG2P
    torch.set_num_threads(3)
    torch.manual_seed(17)
    model = KModel(repo_id="Rabe3/kemetone", config=str(checkout / "config.json"),
                   model=str(checkout / "kemetone.pth")).eval()
    # The checkpoint uses PyTorch's parametrization names. Kokoro 0.9.4
    # silently retries incompatible layers with strict=False. Require every key.
    weights = torch.load(checkout / "kemetone.pth", map_location="cpu", weights_only=True)
    for name, state in weights.items():
        layer = getattr(model, name)
        expected = layer.state_dict()
        fixed = {}
        for key, value in state.items():
            if key not in expected:
                key = key.replace(".parametrizations.weight.original0", ".weight_g")
                key = key.replace(".parametrizations.weight.original1", ".weight_v")
            fixed[key] = value
        # This checkpoint has non-affine instance normalization. Kokoro enables
        # affine parameters for ONNX export. Match the original identity transform.
        for subname, submodule in layer.named_modules():
            if isinstance(submodule, torch.nn.InstanceNorm1d) and submodule.affine:
                fixed.setdefault(subname + ".weight", torch.ones_like(submodule.weight))
                fixed.setdefault(subname + ".bias", torch.zeros_like(submodule.bias))
        layer.load_state_dict(fixed, strict=True)
    del weights
    voice = torch.load(checkout / "voices/kemetone.pt", map_location="cpu", weights_only=True)
    return model, voice, EgyptianG2P()


def main():
    import numpy as np
    import soundfile as sf
    import torch
    home = Path(os.environ["ECU_VOICE_HOME"])
    dest = home / "kemetone-replies"
    dest.mkdir(exist_ok=True)
    model, voice, pronounce = load_model(home)
    for table in (PUBLIC_AR, AR):
        for key, caption in sorted(table.items(), key=lambda kv: kv[0] not in ("wave", "overview", "identity")):
            target = dest / (hashlib.sha256(caption.encode()).hexdigest() + ".wav")
            if target.exists():
                continue
            script = PRONUNCIATION.get(key, caption)
            if table is PUBLIC_AR:
                script = WEB.get(key, script)
            parts = []
            for sentence in re.split(r"(?<=[.!؟]) +", script):
                ipa = pronounce(sentence)
                with torch.inference_mode():
                    y = model(ipa, voice[len(ipa)-1]).cpu().numpy().reshape(-1)
                if np.mean(np.diff(np.signbit(y))) > .32 or not np.isfinite(y).all() or len(y) < 4000 or np.abs(y).max() < 0.02:
                    raise ValueError(key)
                parts.extend((y, np.zeros(3600)))
            wave = np.concatenate(parts)
            temp = target.with_suffix(".tmp.wav")
            sf.write(temp, wave * (0.92 / np.max(np.abs(wave))), 24000, subtype="PCM_16")
            temp.replace(target)
            print(key, round(len(wave) / 24000, 2), flush=True)
    (dest / "ready").write_text("KemeTone, 24000 Hz\n", encoding="utf-8")


if __name__ == "__main__":
    main()
