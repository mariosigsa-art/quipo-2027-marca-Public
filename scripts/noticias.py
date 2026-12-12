"""Busca en Google Noticias lo que hace la competencia y actualiza noticias.json.
Corre solo, todos los días a las 7:00 (hora de Guatemala), con GitHub Actions."""
import json, re, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET, email.utils
GT = datetime.timezone(datetime.timedelta(hours=-6))
MUN = ["Villa Canales","Mixco","Villa Nueva","San Juan Sacatepéquez","San Miguel Petapa","Chinautla","Amatitlán",
       "Santa Catarina Pinula","San José Pinula","Palencia","San Pedro Ayampuc","Fraijanes","San Pedro Sacatepéquez",
       "San Raymundo","Chuarrancho","San José del Golfo","zona 18","zona 7","zona 21","zona 6"]
QUERIES = ['candidato diputado "distrito de Guatemala" 2027', 'candidato diputado "distrito central" 2027',
           'proclama candidatos diputados Guatemala 2027', 'TSE elecciones 2027 Guatemala',
           'diputado Villa Canales', 'diputado Mixco 2027', 'diputado Villa Nueva 2027', 'exalcalde candidato 2027 Guatemala',
           'Villa Canales agua OR violencia OR tránsito', 'Chinautla OR Amatitlán OR Petapa agua OR violencia']
PARTIDOS = ["Raíces","Semilla","Cabal","Valor","Unionista","UNE","VOS","Viva","Todos","Creo","Elefante","Bien","Servir","Azul","Victoria","Podemos","Vamos"]
def tipo(t):
    l = t.lower()
    if "tse" in l or "tribunal supremo" in l or "empadron" in l: return "tse"
    if any(w in l for w in ["homicid","violencia","extors","ataque","pandill","muert","asesin","balazo","armad","sicari"]): return "seguridad"
    if "agua" in l: return "agua"
    if any(w in l for w in ["diputad","candidat","proclam","partido","alcald","asamblea"]): return "competencia"
    return "otro"
def imp(t, mun, tp):
    p = [x for x in PARTIDOS if re.search(r"\b"+re.escape(x)+r"\b", t)]
    if tp == "competencia": return ("Movimiento de " + ", ".join(p) if p else "Movimiento de la competencia") + (f" en {', '.join(mun)}" if mun else "") + ": revisar si toca nuestros sectores."
    if tp == "seguridad": return "Recorridos de día y en grupos de tres" + (f" en {', '.join(mun)}" if mun else "") + "."
    if tp == "agua": return "El agua es nuestro tema principal: usar este caso en reuniones con vecinos."
    if tp == "tse": return "Revisar si cambia alguna fecha o regla para el equipo."
    return "Para conocimiento del equipo."
def fetch(q):
    u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:3d", "hl": "es-419", "gl": "GT", "ceid": "GT:es-419"})
    try:
        x = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
        return ET.fromstring(x).findall(".//item")
    except Exception as e:
        print("error", q, e); return []
old = json.load(open("noticias.json", encoding="utf-8"))
items, seen = [], {n["t"][:60].lower() for n in old.get("noticias", [])}
for q in QUERIES:
    for it in fetch(q):
        title = (it.findtext("title") or "").strip(); link = it.findtext("link") or ""
        src = it.findtext("source") or (title.rsplit(" - ", 1)[-1] if " - " in title else "")
        if " - " in title: title = title.rsplit(" - ", 1)[0]
        try: d = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(GT).date().isoformat()
        except Exception: d = datetime.datetime.now(GT).date().isoformat()
        k = title[:60].lower()
        if not title or k in seen or not link.startswith("https://"): continue
        seen.add(k)
        mun = [m for m in MUN if m.lower() in title.lower()]
        tp = tipo(title)
        if tp == "otro": continue
        if tp in ("seguridad", "agua"):
            k2 = (tp, d, tuple(mun))
            if k2 in seen: continue
            seen.add(k2)
        items.append({"f": d, "t": title, "fuente": src, "url": link, "mun": mun, "tipo": tp, "imp": imp(title, mun, tp)})
hoy = datetime.datetime.now(GT)
limite = (hoy - datetime.timedelta(days=30)).date().isoformat()
orden = {"competencia": 0, "tse": 1, "agua": 2, "seguridad": 3}
todas = sorted(items + [n for n in old.get("noticias", []) if n["f"] >= limite and n.get("tipo") != "otro"], key=lambda n: (n["f"], -orden.get(n["tipo"], 9)), reverse=True)[:30]
nuevas = [n for n in items]
comp = [n for n in nuevas if n["tipo"] == "competencia"]
resumen = (f"Hoy hay {len(nuevas)} noticias nuevas; {len(comp)} son de la competencia. " +
           (f"La principal: {comp[0]['t']}." if comp else "Sin movimientos grandes de la competencia."))
REC = ["Llama a tres líderes de Villa Canales y anota qué partidos visitaron su colonia.",
       "Revisa qué coordinador no ha registrado avance esta semana.",
       "Antes del 29 de marzo habla de problemas y leyes; no pidas el voto ni regales nada.",
       "El agua es el tema que une al distrito: llévalo a cada reunión.",
       "En Mixco y Villa Nueva están 215 mil de los que no votaron: ahí rinde la visita.",
       "Suma un fiscal nuevo hoy: la meta es uno por mesa en Villa Canales.",
       "Guarda la factura de cada gasto y pásala por el partido."]
d = hoy.timetuple().tm_yday
rec = [REC[(d + i) % len(REC)] for i in range(3)]
if any(n["tipo"] == "seguridad" for n in nuevas): rec.insert(0, "Hay noticias de violencia en el distrito: recorridos de día y en grupos de tres.")
json.dump({"actualizado": hoy.isoformat(timespec="minutes"), "resumen": resumen, "recomendaciones": rec[:4], "noticias": todas},
          open("noticias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(resumen)
