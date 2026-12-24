#!/usr/bin/env python3
"""Prueba: ¿puede un modelo gratis escribir el guion y el texto del post (pasos 1 a 4 de workflows/video.md) por medio de OmniRoute?
Uso: probar_omniroute.py <repo privado> <carpeta de salida> <modelo>...   (OmniRoute ya encendido en 127.0.0.1:20128)
Guarda la respuesta de cada modelo. En pantalla solo salen medidas: los registros de este repo son públicos."""
import json, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ads, salida, modelos = sys.argv[1], sys.argv[2], sys.argv[3:]
leer = lambda *p: open(os.path.join(*p), encoding="utf-8").read()
flujo = leer(ads, "workflows/video.md")
pasos = flujo[:flujo.index("## Paso 5.")]
encargo = leer(ads, "encargo-prueba.json")
pedido = f"""{pasos}

--- encargo.json ---
{encargo}
--- fin ---

No tenés herramientas ni internet. Hacé solo los pasos 1, 3 y 4 con este dato ya verificado (es el único dato que podés usar; no agregués otros):
{leer(ads, "dato-prueba.json")}
Respondé SOLO un JSON con: "brief" (5 líneas), "ganchos" (5), "lineas", "voz" (misma cantidad de renglones que lineas, sin contar el "" final), "ingles", "siglas", "prompt", "texto" (texto del post, de usted, con la fuente y WhatsApp 6200 5921), "hashtags" (máximo 3)."""

def probar(m):
    cuerpo = {"model": m, "messages": [{"role": "user", "content": pedido}], "max_tokens": 9000, "stream": False}
    r = urllib.request.Request("http://127.0.0.1:20128/v1/chat/completions", json.dumps(cuerpo).encode(),
                               {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("OMNI_KEY", "local")})
    t, nombre = time.time(), re.sub(r"[^a-z0-9.]+", "-", m.lower())
    try:
        d = json.load(urllib.request.urlopen(r, timeout=280))
    except urllib.error.HTTPError as e:
        print(f"{m}: HTTP {e.code} {e.read()[:300]!r}")
        return
    except Exception as e:
        print(f"{m}: {type(e).__name__}")
        return
    texto = d["choices"][0]["message"].get("content") or ""
    json.dump({"modelo": m, "uso": d.get("usage"), "segundos": round(time.time() - t), "respuesta": texto},
              open(os.path.join(salida, nombre + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        g = json.loads(texto[texto.index("{"):texto.rindex("}") + 1])
        voz = re.sub(r"\[[^\]]*\]", "", " ".join(g["voz"]))
        nota = f"JSON bien · {len(voz.split())} palabras de voz · renglones {len([x for x in g['lineas'] if x])}/{len([x for x in g['voz'] if x])}"
    except Exception as e:
        nota = f"JSON mal ({type(e).__name__})"
    u = d.get("usage") or {}
    print(f"{m}: {round(time.time() - t)} s · entrada {u.get('prompt_tokens')} · salida {u.get('completion_tokens')} · {nota}")


with ThreadPoolExecutor(3) as ex:
    list(ex.map(probar, modelos))
