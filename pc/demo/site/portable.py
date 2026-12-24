"""Bundle Robot Lab in one file. Optionally enable laptop-only Qwen and speech."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import re
import subprocess
from .build import WEB, HERE, OUT, SAMPLES, checked_audio
from .catalog import public_data


def as_uri(file, mime):
    return "data:" + mime + ";base64," + base64.b64encode(file.read_bytes()).decode("ascii")


def bundle(destination, clips, speech=OUT / "speech", ffmpeg=None, comparison=None, qwen=False):
    def read(name):
        return (WEB/name).read_text(encoding="utf8")

    def audio(path):
        if not ffmpeg:
            return as_uri(path, "audio/wav")
        cache = clips / "encoded"
        cache.mkdir(exist_ok=True)
        target = cache / (path.stem + ".mp3")
        if not target.exists() or target.stat().st_mtime < path.stat().st_mtime:
            subprocess.run([str(ffmpeg), "-loglevel", "error", "-y", "-i", str(path),
                            "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "80k",
                            str(target)], check=True)
        return as_uri(target, "audio/mpeg")

    html = read("index.html").replace('<html lang="en">','<html lang="en" data-hosted data-portable>')
    html = re.sub(r'<link rel="preload".*?>|<script type="module".*?</script>', "", html)
    html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; font-src data:; media-src data:; connect-src \'none\'; object-src \'none\'; base-uri \'none\'; form-action \'none\'">')
    html = html.replace('/mark.svg', as_uri(WEB/"mark.svg","image/svg+xml"))
    html = html.replace('/robot.webp',as_uri(WEB/"robot.webp","image/webp"))
    css = read("demo.css")
    if qwen:
        html = html.replace("connect-src 'none'", "connect-src 'self' http://127.0.0.1:11434/api/chat")
        html = html.replace("script-src 'unsafe-inline'", "script-src 'unsafe-inline' 'self'; worker-src 'self'")
        html = html.replace('<span id="chat-mode" class="sr-only">Connecting</span>', "")
        html = html.replace('<h2 id="chat-title">Conversation</h2>',
                            '<div><h2 id="chat-title">Conversation</h2><span id="chat-mode" role="status">Offline</span></div>')
        html = html.replace("The demo plays saved recordings.", "New answers use a local voice on this laptop.")
        css += """
html:not([data-whisper]) #speak {display:none}
.chat-head #chat-mode {display:block;background:transparent;padding:0;margin-top:2px;font-size:11px}
.chat-head .heading {min-width:0}
@media(max-width:480px){.chat-head #chat-mode {max-width:none;font-size:10px}}
"""
    else:
        css += "\n#speak {display:none} "
    for f in (WEB/"fonts").glob("*.woff2"):
        css = css.replace("/fonts/"+f.name,as_uri(f,"font/woff2"))
    html = html.replace('<link rel="stylesheet" href="/demo.css">', "<style>"+css+"</style>")
    html = re.sub(r'<h3>OLED display</h3>.*?<h3>Simulation</h3>',
                  '<h3>Recorded voices</h3><p>Yasmin from VoiceTut speaks Egyptian Arabic. Kokoro Heart speaks English. The demo plays saved recordings.</p><h3>Simulation</h3>',
                  html,flags=re.S)
    html = html.replace('Laptop simulator','Offline simulator').replace("اكتب سؤالك أو قول عايز الروبوت يعمل إيه","اكتب سؤالك")
    data = public_data()
    updates = json.loads((clips/"extra.json").read_text(encoding="utf8"))
    recordings, tour = {}, {}
    samples = {}
    if comparison:
        html = html.replace("data-portable>", "data-portable data-audition>")
        for name in SAMPLES.values():
            checked_audio(comparison / name)
            recordings["/speech/" + name] = audio(comparison / name)
        samples = {key: recordings["/speech/" + name] for key, name in SAMPLES.items()}
    scenes = json.loads((clips/"parts.json").read_text(encoding="utf-8-sig"))
    for li,lang in enumerate(("en","ar")):
        for name in data[lang]:
            filename = lang+"-"+name+".wav"
            path = speech / filename
            if name in updates:
                data[lang][name] = updates[name][li]
                path = clips/"speech"/filename
            recordings["/speech/"+filename] = audio(path)
        for p in scenes:
            key = lang+"-tour-"+p["id"]
            tour[key] = audio(clips/"speech"/(key+".wav"))
    mesh = base64.b64encode(gzip.decompress((WEB/"robot.mesh.gz").read_bytes())).decode("ascii")
    code = """const localFiles = %s;
window.ECU_TOUR = %s;
window.ECU_SAMPLES = %s;
const bytes = encoded => Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
async function fetch(path) {
  if (path === "/robot.mesh") return new Response(bytes("%s"));
  if (path === "/catalog.json") return Response.json(%s);
  if (Object.hasOwn(localFiles,path)) return new Response(bytes(localFiles[path].split(",")[1]));
  throw Error("Unavailable in the offline presentation");
}
""" % (json.dumps(recordings), json.dumps(tour), json.dumps(samples), mesh, json.dumps(data, ensure_ascii=False))
    for name, symbols in [("face-link","FaceLink"),("conversation","Conversation"),("voice","LocalAudio"),
                          ("hardware","parts,cameraPlan,hardwareTour"),("studio","Studio")]:
        module = re.sub(r"^import .*?;\s*","",read(name+".mjs"),flags=re.M).replace("export ","")
        code += "const {"+symbols+"} = (()=>{\n"+module+"\nreturn {"+symbols+"};})();\n"
    site = (HERE/"site.mjs").read_text(encoding="utf8").replace("export function request","function request")
    site = site.replace("microphone: true","microphone: false")
    if qwen:
        # The portable fetch implementation continues to resolve all recorded
        # replies and model assets in memory, even with the server disconnected.
        code = code.replace("async function fetch(path) {", """async function fetch(path, options) {
  if (localVoice && (path === "/api/speech" || path === "/api/transcribe")) {
    return window.fetch(path, {...options, redirect: "error"});
  }""")
        code += (HERE/"local-qwen.mjs").read_text(encoding="utf8").replace("export function ", "function ")
        code += """
const onLaptop = location.protocol === "http:" && ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
const localVoice = onLaptop && document.documentElement.hasAttribute("data-local-voice");
const localMic = localVoice && document.documentElement.hasAttribute("data-whisper");
const LabAudio = withLocalSpeech(LocalAudio, localVoice);
const offline = await (async()=>{\n""" + site + "\nreturn { request };})();\n"
        code += """const website = connectQwen(offline.request, {
  enabled: onLaptop, microphone: localMic, send: window.fetch.bind(window)
});
"""
    else:
        code += "const website = await (async()=>{\n"+site+"\nreturn { request };})();\n"
    demo = read("demo.js")
    demo = demo[demo.index("const stage ="):]
    demo = demo.replace("Speak in English or pick a prompt below.", "Choose a prompt or type a message.")
    demo = demo.replace("اتكلّم بالمصري أو اختار أمر من تحت.", "اكتب بالمصري أو اختار أمر من تحت.")
    demo = demo.replace("اكتب سؤالك أو قول عايز الروبوت يعمل إيه","اكتب سؤالك")
    demo = demo.replace("Browser simulator","Offline simulator")
    demo = demo.replace("Local Whisper is unavailable. Browser dictation may send audio to the browser provider. You’ll be asked first.",
                        "Choose a prompt or type in Arabic or English. This file uses recorded replies and requires no microphone or internet connection.")
    demo = demo.replace("      setupSpeech();","      micAvailable = false;")
    if qwen:
        demo = demo.replace("new LocalAudio()", "new LabAudio()")
        demo = demo.replace('if (source === "conversation" && ticket !== generation) return;',
                            'if (ticket !== generation) return;')
        demo = demo.replace("function cancelReply() {", "function cancelReply() {\n  website.cancel();")
        demo = demo.replace('setText("#chat-mode", modelLabel);', """
  const label = {
    warming: "Qwen · Loading…", ready: "Qwen Instruct · Local",
    unavailable: "Qwen unavailable", offline: "Recorded replies"
  }[status?.model_state];
  setText("#chat-mode", label || modelLabel);
  document.querySelector("#chat-mode").title = status?.failure || "Qwen3 4B Instruct via local Ollama";
""")
        demo = demo.replace("Choose a prompt or type a message.",
            "Choose a prompt or ask Qwen a question.")
        demo = demo.replace("اكتب بالمصري أو اختار أمر من تحت.", "اسأل كيوين بالمصري أو اختار أمر من تحت.")
        demo = demo.replace("  if (!prompts) return;", """  if (!onLaptop) setText("#welcome p", en
    ? "Open Start-Robot-Lab.cmd for Qwen and the microphone. Recorded replies work here."
    : "شغّل Start-Robot-Lab.cmd لكيوين والميكروفون. الردود المسجّلة شغالة هنا.");
  if (!prompts) return;""")
        demo = demo.replace("This file uses recorded replies and requires no microphone or internet connection.",
                            "Use Start-Robot-Lab.cmd for the local microphone and Qwen Instruct.")
        demo = demo.replace("    const note = Array.isArray(result.trace)", """
    if (result.backend === "fallback" && !timeoutSwitch.checked) {
      voiceNote = result.trace[0];
    }
    const note = Array.isArray(result.trace)""")
    html = html.replace("</body>",'<script type="module">\n'+(code+demo).replace("</script","<\\/script")+"\n</script>\n</body>")
    destination.write_text(html, encoding="utf8")
    print(f"Saved {destination}, {len(recordings)} replies, {len(tour)} narration clips.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    parser.add_argument("clips",type=Path)
    parser.add_argument("--speech",type=Path,default=OUT/"speech")
    parser.add_argument("--ffmpeg",type=Path)
    parser.add_argument("--comparison",type=Path)
    parser.add_argument("--qwen",action="store_true",help="Enable local Qwen when served from localhost")
    bundle(**vars(parser.parse_args()))
