"""Busca en Google Noticias SOLO a los candidatos a diputado que harán campaña en el
departamento de Guatemala (Distrito de Guatemala y Distrito Central) y actualiza noticias.json.
Corre solo todos los días a las 6:45 (hora de Guatemala) con GitHub Actions. Gratis."""
import json, re, datetime, urllib.request, urllib.parse, xml.etree.ElementTree as ET, email.utils
GT = datetime.timezone(datetime.timedelta(hours=-6))
MUN = ["Villa Canales","Mixco","Villa Nueva","San Juan Sacatepéquez","San Miguel Petapa","Petapa","Chinautla","Amatitlán",
       "Santa Catarina Pinula","San José Pinula","Palencia","San Pedro Ayampuc","Fraijanes","San Pedro Sacatepéquez",
       "San Raymundo","Chuarrancho","San José del Golfo","zona 18","zona 7","zona 21","zona 6"]
ZONA = MUN + ["distrito de guatemala","distrito guatemala","distrito central","distrito metropolitano","metropolitan",
              "departamento de guatemala","municipios de guatemala","ciudad de guatemala","la capital","capitalino"]
QUERIES = ['candidato diputado "distrito de Guatemala"', 'candidato diputado "distrito central"',
           'diputado "distrito metropolitano" Guatemala', 'planilla diputados municipios de Guatemala',
           'proclama candidatos a diputados Guatemala 2027', 'casilla diputado Guatemala 2027',
           'diputado candidato Mixco', 'diputado candidato Villa Nueva', 'diputado candidato Villa Canales',
           'diputado candidato San Juan Sacatepéquez OR Chinautla OR Amatitlán OR Petapa',
           'diputado reelección distrito Guatemala 2027']
PARTIDOS = ["Raíces","Semilla","Cabal","Valor","Unionista","UNE","VOS","Viva","Todos","TODOS","Creo","CREO","Elefante","Bien","Servir","Azul","Victoria","Podemos","Vamos","VAMOS"]
CLAVE = re.compile(r"diputad|casilla|planilla|curul|congresista|candidat[oa]s? al congreso", re.I)
NO = re.compile(r"presidenc|binomio|alcald|parlacen|deport|fútbol|futbol", re.I)
def rel(t):
    l = t.lower()
    if not CLAVE.search(t): return False
    if NO.search(t) and "diputad" not in l: return False
    return any(z.lower() in l for z in ZONA)
def fetch(q):
    u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:3d", "hl": "es-419", "gl": "GT", "ceid": "GT:es-419"})
    try: return ET.fromstring(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()).findall(".//item")
    except Exception as e: print("error", q, e); return []
old = json.load(open("noticias.json", encoding="utf-8"))
items, seen = [], {n["t"][:60].lower() for n in old.get("noticias", [])}
for q in QUERIES:
    for it in fetch(q):
        title = (it.findtext("title") or "").strip(); link = it.findtext("link") or ""
        src = it.findtext("source") or (title.rsplit(" - ", 1)[-1] if " - " in title else "")
        if " - " in title: title = title.rsplit(" - ", 1)[0]
        k = title[:60].lower()
        if not title or k in seen or not link.startswith("https://") or not rel(title): continue
        seen.add(k)
        try: d = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(GT).date().isoformat()
        except Exception: d = datetime.datetime.now(GT).date().isoformat()
        mun = [m for m in MUN if m.lower() in title.lower()]
        p = [x for x in PARTIDOS if re.search(r"\b"+re.escape(x)+r"\b", title)]
        imp = ("Movimiento de " + ", ".join(dict.fromkeys(x.capitalize() if x.isupper() else x for x in p)) if p else "Movimiento de un candidato") + (f" en {', '.join(mun)}" if mun else " en el departamento") + ": anotar dónde anda y qué ofrece."
        items.append({"f": d, "t": title, "fuente": src, "url": link, "mun": mun, "tipo": "competencia", "imp": imp})
hoy = datetime.datetime.now(GT)
limite = (hoy - datetime.timedelta(days=45)).date().isoformat()
todas = sorted(items + [n for n in old.get("noticias", []) if n["f"] >= limite and n.get("tipo") == "competencia"], key=lambda n: n["f"], reverse=True)[:30]
resumen = (f"{len(items)} noticias nuevas de candidatos a diputado en el departamento de Guatemala. " + (f"La principal: {items[0]['t']}." if items else "Hoy no hubo movimientos nuevos publicados."))
REC = ["Pide a tus líderes que anoten qué candidato a diputado visitó su colonia esta semana.",
       "Compara lo que ofrecen los otros candidatos con tus cinco leyes: agua, obras paralizadas, inversión por colonia, canchas y extorsión.",
       "Antes del 29 de marzo habla de problemas y leyes; no pidas el voto ni regales nada.",
       "Donde la competencia ya pasó, regresa con una propuesta concreta de ley, no con promesas de obra.",
       "En Mixco y Villa Nueva hay más de 215 mil que no votaron: ahí ningún candidato tiene el voto amarrado.",
       "Revisa si algún diputado actual del distrito cambió de partido y qué estructura se lleva."]
dd = hoy.timetuple().tm_yday
json.dump({"actualizado": hoy.isoformat(timespec="minutes"), "resumen": resumen, "recomendaciones": [REC[(dd + i) % len(REC)] for i in range(3)], "noticias": todas},
          open("noticias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(resumen)
