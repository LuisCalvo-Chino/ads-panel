"""Prueba Gemini-TTS (Cloud Text-to-Speech) con la voz Achernar y un prompt de estilo."""
import base64, json, os, urllib.request, urllib.error
TOKEN = os.environ["GCP_TOKEN"]; PROJ = "chino-pc-master-ads"
OUT = "muestras-voz/gemini"; os.makedirs(OUT, exist_ok=True)
TEXTO = json.load(open("trabajos/prueba-mantenimiento-v4/guion.json"))["lineas"]
TEXTO = " ".join(TEXTO)
PROMPT = ("Eres una presentadora joven y cercana de un canal de tecnología en Costa Rica. "
          "Habla en español latinoamericano neutro, con tono cálido, alegre y conversacional, "
          "como si le explicaras algo útil a una amiga. Ritmo natural, sin sonar a locutora leyendo.")
log = []
for modelo in ["gemini-2.5-flash-tts", "gemini-2.5-pro-tts"]:
    for lang in ["es-419", "es-MX"]:
        body = {"input": {"prompt": PROMPT, "text": TEXTO},
                "voice": {"languageCode": lang, "name": "Achernar", "modelName": modelo},
                "audioConfig": {"audioEncoding": "MP3"}}
        req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize",
                                     data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + TOKEN, "x-goog-user-project": PROJ, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                audio = base64.b64decode(json.load(r)["audioContent"])
            open(f"{OUT}/{modelo}-{lang}.mp3", "wb").write(audio)
            log.append(f"ok {modelo} {lang}")
        except urllib.error.HTTPError as e:
            log.append(f"error {modelo} {lang} {e.code}: {e.read().decode()[:300]}")
open(f"{OUT}/resultado.txt", "w").write("\n".join(log))
print("\n".join(log))
