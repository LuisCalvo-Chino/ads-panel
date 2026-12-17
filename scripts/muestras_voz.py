"""Genera muestras de voz con Google Cloud Text-to-Speech para elegir la voz de los videos."""
import base64, json, os, urllib.request

KEY = os.environ["GOOGLE_TTS_API_KEY"]
BASE = "https://texttospeech.googleapis.com/v1"
OUT = "muestras-voz"
TEXTO = ("¿Tu compu suena como turbina y además anda lenta? "
         "El polvo adentro del equipo es la causa más común de sobrecalentamiento. "
         "Por dentro, lo ideal es limpiarla cada tres a seis meses.")

def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None,
                                 headers={"X-Goog-Api-Key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

os.makedirs(OUT, exist_ok=True)
voces = call("/voices?languageCode=es-US")["voices"]
voces = [v for v in voces if v["languageCodes"][0] == "es-US"]
with open(f"{OUT}/voces-disponibles.json", "w") as f:
    json.dump([{"name": v["name"], "genero": v["ssmlGender"]} for v in voces], f, indent=1)

elegidas = [v for v in voces if "Neural2" in v["name"]]
chirp = [v for v in voces if "Chirp3-HD" in v["name"]]
for g in ("FEMALE", "MALE"):
    elegidas += [v for v in chirp if v["ssmlGender"] == g][:3]

for v in elegidas:
    r = call("/text:synthesize", {
        "input": {"text": TEXTO},
        "voice": {"languageCode": "es-US", "name": v["name"]},
        "audioConfig": {"audioEncoding": "MP3"},
    })
    with open(f"{OUT}/{v['name']}.mp3", "wb") as f:
        f.write(base64.b64decode(r["audioContent"]))
    print("ok", v["name"], v["ssmlGender"])
