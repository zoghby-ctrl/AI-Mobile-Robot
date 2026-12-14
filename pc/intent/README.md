# Intent decision table

The local demo sends typed text and transcripts to [classify](parser.py). The hosted build exports the same command phrases into its browser catalog. See [Arabic regression examples](tests/test_regressions.py) and [bilingual prompt checks](../demo/test_voice_demo.py).

## Rules

- Only a whole supported phrase runs. It may include `يا روبوت`, `يا وحش`, `لو سمحت`, `من فضلك` or `please`.
- A supported command written with quote marks asks for clarification.
- Two commands joined by `وبعدين` ask for clarification, **including when one is STOP**. Use the demo's Stop button or say `قف` alone.
- Questions and ordinary talk send no command.

## May be sent to the simulator

| Input | action | args |
| --- | --- | --- |
| `Stop` · `قف` | `stop` | `{}` |
| `Move your hand` · `حرك يدك` | `gesture` | `{"gesture":"wave"}` |
| `Say hello` · `سلم علينا` | `gesture` | `{"gesture":"greeting"}` |
| `Smile`, `Think`, `Look confused`, `Be alert`, `Look sad`, `Reset your face` | `set_emotion` | `emotion` is happy, thinking, confused, alert, sad or idle, respectively |
| `اقف` | `stop` | `{}` |
| `وقّف` | `stop` | `{}` |
| `قِف` | `stop` | `{}` |
| `قف!` | `stop` | `{}` |
| `يا روبوت قف` | `stop` | `{}` |
| `لا، قف` | `stop` | `{}` |
| `لو سمحت قف` | `stop` | `{}` |
| `قف من فضلك` | `stop` | `{}` |
| `لوّح` | `gesture` | `{'gesture': 'wave'}` |
| `لوّح بإيدك` | `gesture` | `{'gesture': 'wave'}` |
| `لو سمحت لوّح بإيدك` | `gesture` | `{'gesture': 'wave'}` |
| `ابتسم` | `set_emotion` | `{'emotion': 'happy'}` |
| `اضحك` | `set_emotion` | `{'emotion': 'happy'}` |
| `ابتسم من فضلك` | `set_emotion` | `{'emotion': 'happy'}` |

## Sends no command

| Input | kind | action | args |
| --- | --- | --- | --- |
| `ما تقفش` | `clarify` | `None` | `{}` |
| `بلاش تقف` | `clarify` | `None` | `{}` |
| `"قف"` | `clarify` | `None` | `{}` |
| `«قف»` | `clarify` | `None` | `{}` |
| `لا، "قف"` | `clarify` | `None` | `{}` |
| `هو قال "قف"` | `chat` | `None` | `{}` |
| `قف؟` | `chat` | `None` | `{}` |
| `لو سمحت ما تقفش` | `clarify` | `None` | `{}` |
| `لو سمحت "قف"` | `clarify` | `None` | `{}` |
| `ما تلوحش` | `clarify` | `None` | `{}` |
| `'لوّح'` | `clarify` | `None` | `{}` |
| `ممكن تلوّح بإيدك؟` | `chat` | `None` | `{}` |
| `ما تبتسمش` | `clarify` | `None` | `{}` |
| `“ابتسم”` | `clarify` | `None` | `{}` |
| `الروبوت كان مبسوط امبارح` | `chat` | `None` | `{}` |
| `لوّح بإيدك وابتسم` | `clarify` | `None` | `{}` |
| `لوّح وابتسم` | `clarify` | `None` | `{}` |
| `قف، لوّح` | `clarify` | `None` | `{}` |
| `لوّح وبعدين قف` | `clarify` | `None` | `{}` |
| `اعمل الحركة دي` | `clarify` | `None` | `{}` |
| `هنسلم المشروع امتى؟` | `chat` | `None` | `{}` |
| `فين الكود` | `chat` | `None` | `{}` |
| `انا مبسوط من المشروع` | `chat` | `None` | `{}` |

## Voice fixtures

Of the transcripts in `pc/voice/stt/stt/examples.py`, only `stop.wav` (`اقف`) runs a command. The others send none. These checks use fixture text, not audio.

## Run

```
python -m pytest pc/intent -q
```
