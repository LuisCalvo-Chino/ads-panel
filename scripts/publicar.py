#!/usr/bin/env python3
"""Publica en Facebook e Instagram las piezas de un día de la cola.

Uso: publicar.py <carpeta_publicacion> <publicacion> <piezas> <redes> <url_base_media>
  piezas: lista separada por comas, en orden (ej. educativo,anuncio)
  redes:  facebook,instagram,historia_marca,historia_personal
Regla de Chino: el anuncio CON precio no va como publicación fija (facebook/instagram), solo en historias.
Lee META_TOKEN del entorno. Nunca imprime el token.
Escribe el resultado en <carpeta_dia_privado>/publicado.json (se va sumando).
"""
import json, os, sys, time, datetime
import requests

G = "https://graph.facebook.com"
GV = "https://graph-video.facebook.com"
PAGE = "942880822251440"
# instagram = feed permanente de la marca; historia_* = historias (marca y personal de Chino)
IG = {"instagram": "17841437227036504", "historia_marca": "17841437227036504",
      "historia_personal": "17841401222588241"}
TOKEN = os.environ["META_TOKEN"]


def limpio(msg):
    return str(msg).replace(TOKEN, "***")


def api(method, url, **kw):
    r = requests.request(method, url, timeout=300, **kw)
    try:
        d = r.json()
    except Exception:
        d = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in d:
        raise RuntimeError(limpio(f"{r.status_code} {d.get('error', d)}"))
    return d


def leyenda(post, red, pieza):
    partes = [post["texto"].strip()]
    if pieza == "anuncio" and red == "facebook" and post.get("whatsapp"):
        partes.append("👉 Escríbame por WhatsApp: " + post["whatsapp"])
    if post.get("hashtags"):
        partes.append(" ".join(post["hashtags"]))
    return "\n\n".join(partes)


def token_pagina():
    return api("GET", f"{G}/{PAGE}", params={"fields": "access_token", "access_token": TOKEN})["access_token"]


def fb(pieza, post, archivo, ptoken):
    msg = leyenda(post, "facebook", pieza)
    with open(archivo, "rb") as f:
        if pieza == "educativo":
            d = api("POST", f"{GV}/{PAGE}/videos", data={"description": msg, "access_token": ptoken},
                    files={"source": ("video.mp4", f, "video/mp4")})
            vid = d["id"]
            return {"id": vid, "enlace": f"https://www.facebook.com/{PAGE}/videos/{vid}"}
        d = api("POST", f"{G}/{PAGE}/photos", data={"message": msg, "access_token": ptoken},
                files={"source": ("banner.png", f, "image/png")})
        pid = d.get("post_id") or d["id"]
        try:
            link = api("GET", f"{G}/{pid}", params={"fields": "permalink_url", "access_token": ptoken})["permalink_url"]
        except Exception:
            link = f"https://www.facebook.com/{pid}"
        return {"id": pid, "enlace": link}


def ig(red, pieza, post, url, local=None):
    cuenta = IG[red]
    datos = {"access_token": TOKEN}
    if red.startswith("historia_"):
        datos["media_type"] = "STORIES"
        datos["video_url" if pieza == "educativo" else "image_url"] = url
    elif pieza == "educativo":
        datos.update(media_type="REELS", video_url=url, share_to_feed="true", caption=leyenda(post, red, pieza))
    else:
        datos.update(image_url=url, caption=leyenda(post, red, pieza))
    cid = None
    if pieza == "educativo" and local:
        # Subida directa del video (no depende del tipo de archivo que entregue el servidor web)
        try:
            d2 = {k: v for k, v in datos.items() if k != "video_url"}
            d2["upload_type"] = "resumable"
            r = api("POST", f"{G}/{cuenta}/media", data=d2)
            tam = os.path.getsize(local)
            with open(local, "rb") as f:
                up = requests.post(r["uri"], data=f, timeout=600, headers={
                    "Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(tam)})
            if up.status_code >= 400:
                raise RuntimeError(limpio(f"subida {up.status_code} {up.text[:200]}"))
            cid = r["id"]
        except Exception as e:
            print("Subida directa a Instagram falló, uso la URL:", limpio(e))
    if not cid:
        cid = api("POST", f"{G}/{cuenta}/media", data=datos)["id"]
    for _ in range(60):  # hasta ~10 min
        st = api("GET", f"{G}/{cid}", params={"fields": "status_code,status", "access_token": TOKEN})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no aceptó el archivo: {st}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram tardó demasiado procesando el archivo")
    mid = api("POST", f"{G}/{cuenta}/media_publish", data={"creation_id": cid, "access_token": TOKEN})["id"]
    try:
        link = api("GET", f"{G}/{mid}", params={"fields": "permalink", "access_token": TOKEN}).get("permalink")
    except Exception:
        link = None
    return {"id": mid, "enlace": link}


def main():
    carpeta, dia, piezas, redes, base = sys.argv[1:6]
    salida = os.path.join(carpeta, "publicado.json")
    hecho = json.load(open(salida)) if os.path.exists(salida) else {}
    ptoken = None
    fallos = 0
    for pieza in piezas.split(","):
        post = json.load(open(os.path.join(carpeta, pieza, "post.json")))
        local = os.path.join(carpeta, pieza, "video.mp4" if pieza == "educativo" else "banner-feed.png")
        con_precio = False
        if pieza == "anuncio":
            b = os.path.join(carpeta, "anuncio", "banner.json")
            con_precio = os.path.exists(b) and isinstance(json.load(open(b)).get("precio"), (int, float))
        for red in redes.split(","):
            clave = f"{pieza}.{red}"
            if hecho.get(clave, {}).get("id") or hecho.get(clave, {}).get("omitido"):
                print(f"{clave}: ya hecho, se salta")
                continue
            if con_precio and red in ("facebook", "instagram"):
                hecho[clave] = {"omitido": "anuncio con precio: solo historias"}
                print(f"{clave}: omitido (anuncio con precio, solo historias)")
                json.dump(hecho, open(salida, "w"), ensure_ascii=False, indent=1)
                continue
            try:
                if red == "facebook":
                    ptoken = ptoken or token_pagina()
                    res = fb(pieza, post, local, ptoken)
                else:
                    nombre = "educativo.mp4" if pieza == "educativo" else (
                        "anuncio-historia.jpg" if red.startswith("historia_") else "anuncio-feed.jpg")
                    res = ig(red, pieza, post, f"{base}/{nombre}", local if pieza == "educativo" else None)
                res["fecha"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                print(f"{clave}: publicado {res.get('enlace')}")
            except Exception as e:
                fallos += 1
                res = {"error": limpio(e)}
                print(f"{clave}: ERROR {res['error']}")
            hecho[clave] = res
            json.dump(hecho, open(salida, "w"), ensure_ascii=False, indent=1)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
