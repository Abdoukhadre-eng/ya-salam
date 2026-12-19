#!/usr/bin/env python3
"""Ya Salam — récupère les nouvelles vidéos de la chaîne YouTube YA SALAMOU TV
et les enregistre dans videos-auto.json (lu par l'application).
Lancé toutes les heures par GitHub Actions. N'efface jamais une vidéo déjà enregistrée.
Conçu et développé par Abdoukhadre Boye."""
import json, re, sys, os, urllib.request
import xml.etree.ElementTree as ET

HANDLE = "yasalamoutv"
FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "videos-auto.json")
UA = {"User-Agent": "Mozilla/5.0 (YaSalam bot)", "Accept-Language": "fr"}

CATEGORIES = [  # (mots dans le titre, catégorie) — le premier qui correspond gagne
    (r"t[ée]m[oô]i?gn", "Témoignages"),
    (r"magal|ziar|ziarra|kazu|kaz[ou]", "Magal & Ziar"),
    (r"wolofal|khassa|xassa|xassida|khassida|qasida|qassida|zikr|kourel|chant", "Wolofal & Khassaïdes"),
    (r"discours|wakh?tan|waxtaan|conf[ée]rence|causerie|sermon|khoutba|serigne .* parle", "Discours & Wakhtan"),
    (r"documentaire|histoire|history|biographie", "Documentaires"),
]

def lire(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def categorie(titre):
    t = titre.lower()
    for motif, cat in CATEGORIES:
        if re.search(motif, t):
            return cat
    return "Autres"

def temoin(titre):
    m = re.search(r"t[ée]m[oô]i?gnage\s+(?:de|d['’]|du|des)\s*(.+?)\s+sur\b", titre, re.I)
    return m.group(1).strip(" -:") if m else ""

def id_chaine(donnees):
    if donnees.get("channel_id"):
        return donnees["channel_id"]
    page = lire(f"https://www.youtube.com/@{HANDLE}")
    m = (re.search(r'"externalId":"(UC[\w-]{22})"', page) or re.search(r'"channelId":"(UC[\w-]{22})"', page)
         or re.search(r'/channel/(UC[\w-]{22})', page))
    if not m:
        sys.exit("Identifiant de la chaîne introuvable")
    return m.group(1)

def lire_flux(xml):
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    sortie = []
    for e in ET.fromstring(xml).findall("a:entry", ns):
        vid = e.findtext("yt:videoId", namespaces=ns)
        titre = (e.findtext("a:title", namespaces=ns) or "").strip()
        date = (e.findtext("a:published", namespaces=ns) or "")[:10]
        if vid and titre:
            sortie.append({"titre": titre, "temoin": temoin(titre), "categorie": categorie(titre),
                           "date": date, "lien": f"https://www.youtube.com/watch?v={vid}"})
    return sortie

def main():
    try:
        donnees = json.load(open(FICHIER, encoding="utf-8"))
    except FileNotFoundError:
        donnees = {"videos": []}
    donnees["channel_id"] = id_chaine(donnees)
    flux = lire(f"https://www.youtube.com/feeds/videos.xml?channel_id={donnees['channel_id']}")
    connus = {v["lien"] for v in donnees["videos"]}
    nouvelles = [v for v in lire_flux(flux) if v["lien"] not in connus]
    donnees["videos"] = sorted(nouvelles + donnees["videos"], key=lambda v: v["date"], reverse=True)
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{len(nouvelles)} nouvelle(s) vidéo(s), {len(donnees['videos'])} au total")

if __name__ == "__main__":
    main()
