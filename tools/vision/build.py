"""Build a single offline page. Run with Python only when rebuilding."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "pc/vision"
cache = ROOT / "build/visionpkg/vladmandic-face-api-1.7.15.tgz"
if not cache.exists():
    cache.parent.mkdir(exist_ok=True, parents=True)
    with urlopen("https://registry.npmjs.org/@vladmandic/face-api/-/face-api-1.7.15.tgz", timeout=90) as r:
        cache.write_bytes(r.read())
data = cache.read_bytes()
if hashlib.sha256(data).hexdigest() != "0d77fffeef362ef9c0939cf6c567f3a2e8e177f114fa257a3270cbd2e509b031":
    raise ValueError("Unexpected face-api archive")
with tarfile.open(fileobj=io.BytesIO(data)) as archive:
    def read(path):
        return archive.extractfile("package/" + path).read()

    models = {}
    for key, name in [("tinyFaceDetector", "tiny_face_detector"),
                      ("faceLandmark68TinyNet", "face_landmark_68_tiny"),
                      ("faceRecognitionNet", "face_recognition")]:
        stem = "model/" + name + "_model"
        weights = json.loads(read(stem + "-weights_manifest.json"))[0]["weights"]
        models[key] = [weights, base64.b64encode(read(stem + ".bin")).decode()]
    lib = read("dist/face-api.js").decode().replace("</script", "<\\/script")
    license_text = read("LICENSE").decode()
cache = cache.with_name("tensorflow-tfjs-backend-wasm-4.22.0.tgz")
if not cache.exists():
    with urlopen("https://registry.npmjs.org/@tensorflow/tfjs-backend-wasm/-/tfjs-backend-wasm-4.22.0.tgz", timeout=90) as r:
        cache.write_bytes(r.read())
data = cache.read_bytes()
if hashlib.sha256(data).hexdigest() != "5cd6f5e18657c12fb94f4ec3dcef485c8c1a9ca39f3ef1d261c1cb13c1a231c3":
    raise ValueError("Unexpected WASM archive")
with tarfile.open(fileobj=io.BytesIO(data)) as archive:
    wasm = {name: base64.b64encode(read("dist/" + name)).decode()
            for name in ["tfjs-backend-wasm" + suffix + ".wasm"
                         for suffix in ("", "-simd", "-threaded-simd")]}
page = (HERE / "viewer.html").read_text(encoding="utf8")
page = page.replace("/*LIB*/", lib).replace("/*MODELS*/", json.dumps(models))
page = page.replace("/*WASM*/", json.dumps(wasm)).replace("/*WORKER*/", (HERE / "worker.js").read_text(encoding="utf8"))
page = page.replace("/*APP*/", (HERE / "viewer.js").read_text(encoding="utf8"))
apache = ROOT / "firmware/Board-sketches/RobotCamera/LICENSE-APACHE-2.0.txt"
page = page.replace("LICENSE_TEXT", license_text + "\nTensorFlow.js WASM 4.22.0, Google LLC\n" + apache.read_text(encoding="utf8"))
dest = ROOT / "build/Robot-Vision.html"
dest.write_text(page, encoding="utf8")
print(dest)
