#!/usr/bin/env bash
# Uso: bash scripts/compartir.sh <post.json> <publicado.json o -> <video.mp4> <publicación>
# Sube el video a la rama media del repo público en compartir/ (solo queda el último compartido),
# espera a que el enlace funcione y manda al celular el mensaje para WhatsApp con el video.
# Correr con ADS_TOKEN y NTFY_TOPIC, desde una carpeta cuyo git use ADS_TOKEN (ej. priv/).
set -uo pipefail
POST=$(realpath "$1"); PUBJ=$([ "$2" = "-" ] && echo - || realpath "$2"); V="$3"; P="$4"
AQUI=$(cd "$(dirname "$0")" && pwd)
MEDIA=$(git rev-parse --show-toplevel 2>/dev/null)/herramientas/media.sh
REPO=LuisCalvo-Chino/ads-panel
if [ -s "$V" ]; then
  T=$(mktemp -d); mkdir -p "$T/$P"; cp "$V" "$T/$P/ChinoPCMaster.mp4"
  bash "$MEDIA" borrar $REPO compartir >/dev/null 2>&1 || true
  if bash "$MEDIA" subir $REPO "$T" compartir; then
    URL="https://raw.githubusercontent.com/$REPO/media/compartir/$P/ChinoPCMaster.mp4"
    for i in $(seq 1 24); do curl -sfI "$URL" >/dev/null && break; sleep 5; done
    curl -sfI "$URL" >/dev/null && export VIDEO_URL="$URL"
  fi
fi
python3 "$AQUI/compartir.py" "$POST" "$PUBJ" "$V"
