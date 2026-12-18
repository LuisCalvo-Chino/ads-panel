"""Uso: python3 compartir.py <post.json del educativo o historial/educativos/<pub>.json> <publicado.json o -> [video.mp4]
Pedido de Chino (18/12/2026): cada vez que sale una publicación, le llega al celular (ntfy) un mensaje
listo para compartir en sus grupos de WhatsApp, con el video adjunto y un botón que abre WhatsApp
con el texto ya escrito. Trato de usted, cálido, máximo un emoji.
Variables: NTFY_TOPIC."""
import json, os, subprocess, sys, tempfile, urllib.parse, urllib.request

IG = "https://www.instagram.com/chino_pcmaster"
FB = "https://www.facebook.com/942880822251440"
WA = "https://wa.me/50662005921"
LIMITE = 14 * 1024 * 1024  # ntfy.sh acepta adjuntos de hasta 15 MB

post = json.load(open(sys.argv[1]))
pub = post.get("publicado") if sys.argv[2] == "-" else json.load(open(sys.argv[2]))
video = sys.argv[3] if len(sys.argv) > 3 and os.path.exists(sys.argv[3]) else None
topic = os.environ.get("NTFY_TOPIC")
if not topic:
    sys.exit(0)

enlace = ((pub.get("educativo.instagram") or {}).get("enlace")
          or (pub.get("educativo.facebook") or {}).get("enlace") or IG)
tema = (post.get("tema") or "").strip().rstrip(".")
texto = (f"¡Hola! Les comparto un dato útil de Chino PC Master 💡\n"
         f"{tema}.\n\n"
         f"Mírenlo aquí: {enlace}\n\n"
         f"Si les sirve, sígannos para más consejos:\n"
         f"Instagram: {IG}\n"
         f"Facebook: {FB}\n\n"
         f"¿Ocupa ayuda con su compu, su red o su negocio? Escríbame y lo vemos juntos: {WA}")

# Botón que abre WhatsApp con el mensaje listo para elegir el grupo
wa_share = "https://wa.me/?text=" + urllib.parse.quote(texto)
cab = {
    "Title": "Listo para compartir en WhatsApp",
    "Tags": "outbox_tray",
    "Actions": f"view, Compartir en WhatsApp, {wa_share}, clear=false",
}
params = {"message": texto}

datos = b""
if video:
    if os.path.getsize(video) > LIMITE:
        chico = os.path.join(tempfile.mkdtemp(), "video.mp4")
        try:
          subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=720:-2", "-c:v", "libx264", "-crf", "28",
                        "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", chico], check=True)
          video = chico
        except Exception as e:
            print("No se pudo achicar el video:", e)
    if os.path.getsize(video) <= LIMITE:
        datos = open(video, "rb").read()
        params["filename"] = "ChinoPCMaster.mp4"

url = f"https://ntfy.sh/{topic}?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
req = urllib.request.Request(url, data=datos, method="PUT", headers=cab)
with urllib.request.urlopen(req, timeout=120) as r:
    print("ntfy:", r.status, "con video" if datos else "sin video")
