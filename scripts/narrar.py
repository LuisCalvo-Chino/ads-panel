"""Narra cada trabajos/*/guion.json con la voz oficial: Gemini 2.5 Pro TTS, voz Achernar, español latino.
Lee el guion completo de corrido (entonación natural). Salida: trabajos/<id>/voz/completo.mp3.
Autenticación: token de federación de identidad (GCP_TOKEN), sin claves."""
import base64, glob, json, os, urllib.request

TOKEN = os.environ["GCP_TOKEN"]
PROYECTO = "chino-pc-master-ads"
VOZ = {"languageCode": "es-419", "name": "Achernar", "modelName": "gemini-2.5-pro-tts"}
PROMPT = ("Eres una presentadora joven y cercana de un canal de tecnología en Costa Rica. "
          "Habla en español latinoamericano neutro, con tono cálido, alegre y conversacional, "
          "como si le explicaras algo útil a una amiga. Ritmo natural, sin sonar a locutora leyendo.")

def tts(texto, prompt):
    body = {"input": {"prompt": prompt, "text": texto}, "voice": VOZ,
            "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 44100}}
    req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + TOKEN,
                                          "x-goog-user-project": PROYECTO,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return base64.b64decode(json.load(r)["audioContent"])

for g in sorted(glob.glob("trabajos/*/guion.json")):
    d = json.load(open(g))
    out = os.path.join(os.path.dirname(g), "voz", "completo.mp3")
    if os.path.exists(out):
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    texto = " ".join(l for l in d["lineas"] if l)
    open(out, "wb").write(tts(texto, d.get("prompt", PROMPT)))
    print("ok", out)
