#!/usr/bin/env python3
"""Prueba: ¿se pueden leer las tendencias de Google en Costa Rica sin clave? Solo datos públicos."""
import json, time, urllib.parse, urllib.request, http.cookiejar, xml.etree.ElementTree as ET

abre = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
abre.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"), ("Accept-Language", "es-CR,es")]

def bajar(url, **q):
    with abre.open(url + ("?" + urllib.parse.urlencode(q) if q else ""), timeout=15) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")

def prueba(nombre, f):
    print(f"\n== {nombre}")
    try: f()
    except Exception as e: print("FALLÓ:", type(e).__name__, str(e)[:120])
    time.sleep(2)

def rss(geo):
    items = ET.fromstring(bajar("https://trends.google.com/trending/rss", geo=geo)).iter("item")
    print(" | ".join(f"{i.findtext('title')} ({i.findtext('{https://trends.google.com/trending/rss}approx_traffic')})" for i in items) or "vacío")

def sugerencias(semilla):
    print(json.loads(bajar("https://suggestqueries.google.com/complete/search", client="firefox", hl="es", gl="cr", q=semilla))[1])

def relacionadas(palabra, geo):
    try: bajar("https://trends.google.com/trends/explore", geo=geo)  # deja la cookie
    except Exception: pass
    req = json.dumps({"comparisonItem": [{"keyword": palabra, "geo": geo, "time": "today 3-m"}], "category": 0, "property": ""})
    d = json.loads(bajar("https://trends.google.com/trends/api/explore", hl="es", tz="360", req=req)[4:])
    w = next(x for x in d["widgets"] if x["id"].startswith("RELATED_QUERIES"))
    r = json.loads(bajar("https://trends.google.com/trends/api/widgetdata/relatedsearches", hl="es", tz="360", req=json.dumps(w["request"]), token=w["token"])[5:])
    for lista, tipo in zip(r["default"]["rankedList"], ("más buscadas", "subiendo")):
        print(f"{tipo}:", ", ".join(f"{k['query']} ({k['formattedValue']})" for k in lista["rankedKeyword"][:10]) or "sin datos")

for g in ("CR", "CR-SJ"):
    prueba(f"Lo más buscado hoy {g}", lambda g=g: rss(g))
for s in ("como configurar ", "mi wifi ", "mi computadora ", "mi correo ", "como automatizar "):
    prueba(f"Sugerencias: {s}", lambda s=s: sugerencias(s))
for p, g in (("wifi", "CR"), ("computadora", "CR"), ("wifi", "CR-SJ")):
    prueba(f"Búsquedas relacionadas con {p} en {g}", lambda p=p, g=g: relacionadas(p, g))
