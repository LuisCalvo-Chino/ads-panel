"""Convierte cada línea de trabajos/*/guion.json en un MP3 por voz, con Google Cloud Text-to-Speech.
Salida: trabajos/<id>/voz/<voz>/NN.mp3. Solo procesa guiones que aún no tienen audio."""
import base64, glob, json, os, urllib.request

KEY = os.environ["GOOGLE_TTS_API_KEY"]
URL = "https://texttospeech.googleapis.com/v1/text:synthesize"

def tts(texto, voz):
    body = {"input": {"text": texto},
            "voice": {"languageCode": "es-US", "name": voz},
            "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 44100}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"X-Goog-Api-Key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return base64.b64decode(json.load(r)["audioContent"])

for g in sorted(glob.glob("trabajos/*/guion.json")):
    d = json.load(open(g))
    base = os.path.dirname(g)
    for voz in d["voces"]:
        out = os.path.join(base, "voz", voz)
        if os.path.isdir(out):
            continue
        os.makedirs(out)
        if d.get("modo") == "continuo":
            # Todo el guion en una sola lectura: entonación más natural.
            texto = " ".join(l for l in d["lineas"] if l)
            open(os.path.join(out, "completo.mp3"), "wb").write(tts(texto, voz))
        else:
            for i, linea in enumerate(d["lineas"]):
                open(os.path.join(out, f"{i:02d}.mp3"), "wb").write(tts(linea, voz))
        print("ok", base, voz)
