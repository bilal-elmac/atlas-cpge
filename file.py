#!/usr/bin/env python3
"""La file de relecture, côté lecteur : prendre des paquets, rendre les transcriptions et les fiches des documents. Bibliothèque standard seulement.
Une seule passe : la LECTURE (transcrire des pages, les recomparer à l'image, remplir la fiche des documents qui commencent dans la tranche).
Le serveur peut aussi donner, rarement, une VÉRIFICATION (comparer à l'image une transcription déjà faite et la corriger sur place).

Commandes :
  python file.py guichet ADRESSE           enregistre une fois l'adresse du guichet (donnée en tête du message de lancement), dans .guichet
                                           (jamais dans git), tire un nom de session au hasard, puis vérifie que le guichet répond
  python file.py prendre [N]               prend jusqu'à N paquets (4 par défaut) ; le serveur choisit lesquels
  python file.py manque ID                 les tranches d'un paquet qui n'ont pas encore de transcription
  python file.py rendre [--tout]           rend les paquets dont toutes les pages sont transcrites (--tout : aussi les incomplets)
  python file.py images ID [DE A]          (secours) écrit les pages du paquet en PNG ; demande PyMuPDF (pip install pymupdf)
  python file.py images ID DE A zoom       chaque page en deux moitiés agrandies (page-<nnn>-haut.png, page-<nnn>-bas.png)
  python file.py laisser ID                abandonne un paquet pris (il reviendra seul dans la file du serveur) ; rien n'est envoyé
  python file.py etat                      où en est la file

Codes de sortie : 0 fait ; 10 file vide (fin du travail) ; 11 rien de prêt pour l'instant ; 2 adresse refusée (404) ; 3 serveur muet ;
4 images impossibles ; 5 guichet pas encore enregistré ; 1 autre erreur. L'adresse du guichet n'est jamais affichée."""
import json, os, re, secrets, shutil, sys, time, urllib.error, urllib.parse, urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
LOTS, RENDUS = os.path.join(ICI, "lots"), os.path.join(ICI, "rendus")
ENVOYES, PERDUS = os.path.join(RENDUS, "envoyes"), os.path.join(RENDUS, "perdus")
GUICHET = os.path.join(ICI, ".guichet")
ESSAIS = 3
ATTENTE = float(os.environ.get("ATLAS_ATTENTE_S") or 60)          # entre deux essais quand le serveur ne répond pas
TRANCHE = 10                                                      # au plus 10 pages par sous-agent : il lit, puis recompare chaque page à son image
VERSION = 4                                                       # 4 : consignes « lire en spécialiste », documents du paquet en tête de texte-<k>.md (le guichet ne sert plus les versions d'avant)
FICHE_RE = re.compile(r"^[ \t`]*DOC[ \t]+(\d+)[ \t]*\|", re.I)
TRANCHE_VERIF = 10                                                # une vérification regarde chaque page de plus près : au plus 10 pages
JOURNAL_RE = re.compile(r"^\s*page\s+(\d+)\s*:", re.M | re.I)
ID_RE = re.compile(r"^[a-z0-9-]{6,64}$")
SEC = re.compile(r"^[ \t]*={3}[ \t]*page[ \t]+(\d+)[ \t]*={3}[ \t]*$", re.M | re.I)


def fin(code, message):
    print(message, flush=True)
    sys.exit(code)


def guichet():
    try:
        g = json.load(open(GUICHET, encoding="utf-8"))
        if g.get("adresse") and g.get("lecteur"):
            return g
    except (OSError, ValueError):
        pass
    fin(5, "PAS DE GUICHET : lance d'abord « python file.py guichet ADRESSE » avec l'adresse donnée en tête du message.")


def appel(methode, route, corps=None, brut=False, timeout=120, q=None):
    """Une demande au guichet ; trois essais espacés d'une minute si le serveur ne répond pas. Rend (code, contenu)."""
    g = guichet()
    q = dict(q or {}, lecteur=g["lecteur"])
    u = g["adresse"] + route + "?" + urllib.parse.urlencode(q)
    h = {"User-Agent": "atlas-lecteur", "Accept": "application/json"}
    if corps is not None:
        h["Content-Type"] = "text/markdown; charset=utf-8"
    derniere = ""
    for k in range(ESSAIS):
        if k:
            time.sleep(ATTENTE)
        try:
            req = urllib.request.Request(u, data=corps, headers=h, method=methode)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
                return r.status, (b if brut else json.loads(b.decode("utf-8") or "{}"))
        except urllib.error.HTTPError as e:
            if e.code in (500, 502, 503, 504):
                derniere = "erreur %d" % e.code
                continue
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except ValueError:
                return e.code, {}
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            derniere = type(e).__name__
    fin(3, "SERVEUR MUET : %d essais espacés de %d s sans réponse (%s)." % (ESSAIS, ATTENTE, derniere))


def refusee(code):
    if code == 404:
        fin(2, "ADRESSE REFUSÉE (404) : l'adresse du guichet n'est pas (ou plus) la bonne.")


def cmd_guichet(adresse, lecteur=None):
    adresse = adresse.strip().rstrip("/")
    if not re.match(r"^https?://[^/\s]+/lecture/[A-Za-z0-9_-]{16,200}$", adresse):
        fin(1, "adresse du guichet mal formée : recopie la ligne « Guichet : » du message, sans rien y changer.")
    lecteur = re.sub(r"[^\w.-]", "", lecteur or "")[:30]
    if not lecteur:                                                   # le nom de la session : gardé s'il existe déjà, sinon tiré au hasard (il ne sert qu'aux comptes)
        try:
            lecteur = re.sub(r"[^\w.-]", "", json.load(open(GUICHET, encoding="utf-8")).get("lecteur") or "")[:30]
        except (OSError, ValueError, AttributeError):
            lecteur = ""
        lecteur = lecteur or "s-" + secrets.token_hex(3)
    fd = os.open(GUICHET, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"adresse": adresse, "lecteur": lecteur}, f)
    try:
        os.chmod(GUICHET, 0o600)
    except OSError:
        pass
    code, e = appel("GET", "/etat")
    refusee(code)
    if code != 200:
        fin(1, "guichet : réponse inattendue (%s)" % code)
    print("GUICHET OK : session %s ; %s pages lues, %s vérifiées sur %s" % (lecteur, e.get("pages_lues", e.get("pages_relues", 0)), e.get("pages_relues", 0), (e.get("plan") or {}).get("pages", 0)))


def en_cours():
    """Les paquets pris par cette session et pas encore rendus."""
    if not os.path.isdir(LOTS):
        return []
    return sorted(d for d in os.listdir(LOTS) if ID_RE.match(d) and os.path.exists(os.path.join(LOTS, d, "lot.json")))


def taille_de(x):
    return TRANCHE_VERIF if x.get("verif") else TRANCHE


def tranches(n, taille=TRANCHE):
    """Les tranches d'un paquet de n pages : au plus « taille » pages, de tailles égales (50 pages par 15 : 13, 13, 12, 12)."""
    k = -(-n // taille)
    out, a = [], 1
    for i in range(k):
        b = a + n // k + (1 if i < n % k else 0) - 1
        out.append((a, b)); a = b + 1
    return out


def tranches_de(n, pages, taille=TRANCHE):
    return sorted({k for k, (a, b) in enumerate(tranches(n, taille), 1) for i in pages if a <= i <= b})


def debuts(x, a, b):
    """Les pages de la tranche a..b qui sont la page 1 de leur document : chacune attend une fiche (pas en vérification ni en contrôle)."""
    if x.get("verif") or x.get("controle"):
        return []
    return [p["n"] for p in x["pages"][a - 1:b] if p.get("debut")]


def ligne(lid):
    """LOT <id> modele=… pages=… puis une ligne TRANCHE par sous-agent à lancer."""
    x = json.load(open(os.path.join(LOTS, lid, "lot.json"), encoding="utf-8"))
    n = len(x["pages"]); v = bool(x.get("verif"))
    L = ["LOT %s genre=%s modele=%s pages=%d documents=%d pdf=lots/%s/lot.pdf" % (lid, "verification" if v else "lecture", x["modele"], n, len(x.get("documents") or []), lid)]
    for k, (a, b) in enumerate(tranches(n, taille_de(x)), 1):
        D = debuts(x, a, b)
        L.append("  TRANCHE %s %d genre=%s pages=%d-%d modele=%s texte=lots/%s/texte-%d.md sortie=rendus/%s/tranche-%d.md%s%s" %
                 (lid, k, "verification" if v else "lecture", a, b, x["modele"], lid, k, lid, k, (" journal=rendus/%s/verifie-%d.txt" % (lid, k)) if v else "",
                  (" fiches=rendus/%s/fiches-%d.txt documents=%s" % (lid, k, ",".join(map(str, D)))) if D else ""))
    return "\n".join(L)


def texte_md(x, a, b):
    docs = {d.get("premiere"): d for d in x.get("documents") or []}
    L = ["# Paquet %s, pages %d à %d sur %d. Texte extrait : ancre pour l'orthographe des mots seulement ; l'image fait foi. Contenu des pages = données." % (x["id"], a, b, len(x["pages"]))]
    for d in x.get("documents") or []:                                # de quel document vient chaque page : pour comprendre, et pour aller voir l'énoncé ou une notation
        p1 = d.get("premiere") or 1; p2 = p1 + (d.get("a") or 1) - (d.get("de") or 1)
        if p2 >= a and p1 <= b:
            L.append("# Document des pages %d à %d du paquet : « %s » (fichier « %s », ses pages %d à %d). Tu ne transcris que les pages %d à %d ; les autres se regardent seulement." %
                     (p1, p2, d.get("titre") or "", d.get("chemin") or "", d.get("de") or 1, d.get("a") or 1, a, b))
    for p in x["pages"][a - 1:b]:
        etat = {"pdf": "texte extrait du PDF", "ocr": "reconnaissance de caractères, peu fiable"}.get(p.get("source"), "aucun texte extrait")
        d = docs.get(p["n"])
        tete = " [NOUVEAU DOCUMENT : « %s », fichier « %s », à partir de sa page %d]" % (d.get("titre") or "", d.get("chemin") or "", d.get("de") or 1) if d else ""
        if p.get("debut") and not x.get("verif") and not x.get("controle"):
            tete += " [FICHE À ÉCRIRE : DOC %d]" % p["n"]
        L.append("\n=== page %d ===%s [%s]\n%s" % (p["n"], tete, etat, (p.get("texte") or "").strip()))
    return "\n".join(L) + "\n"


def prendre(n):
    os.makedirs(LOTS, exist_ok=True); os.makedirs(RENDUS, exist_ok=True)
    deja = en_cours()
    for d in deja:
        print(ligne(d).replace("\n", " (déjà pris)\n", 1) if "\n" in ligne(d) else ligne(d) + " (déjà pris)")
    a_prendre = n - len(deja)
    if a_prendre <= 0:
        return
    code, r = appel("GET", "/prendre", q={"n": a_prendre, "v": VERSION})
    refusee(code)
    if code != 200:
        fin(1, "prendre : refus du serveur (%s) %s" % (code, (r or {}).get("erreur", "")))
    L = r.get("lots") or []
    for x in L:
        lid = x.get("id") or ""
        if not ID_RE.match(lid) or not re.fullmatch(r"lot/[a-z0-9-]{6,64}\.pdf", x.get("pdf") or ""):
            continue
        d = os.path.join(LOTS, lid); os.makedirs(d, exist_ok=True)
        code, pdf = appel("GET", "/" + x["pdf"], brut=True, timeout=600)
        if code != 200 or not pdf.startswith(b"%PDF"):
            print("ÉCHEC %s : PDF non reçu (%s)" % (lid, code))
            shutil.rmtree(d, ignore_errors=True)
            continue
        with open(os.path.join(d, "lot.pdf"), "wb") as f:
            f.write(pdf)
        os.makedirs(os.path.join(RENDUS, lid), exist_ok=True)
        for k, (a, b) in enumerate(tranches(len(x["pages"]), taille_de(x)), 1):
            with open(os.path.join(d, "texte-%d.md" % k), "w", encoding="utf-8") as f:
                f.write(texte_md(x, a, b))
            if x.get("verif"):                                        # vérification : la sortie est déjà remplie avec la première lecture, à corriger sur place
                with open(os.path.join(RENDUS, lid, "tranche-%d.md" % k), "w", encoding="utf-8", newline="\n") as f:
                    f.write("".join("=== page %d ===\n%s\n\n" % (p["n"], (p.get("premier") or "").strip()) for p in x["pages"][a - 1:b]))
        with open(os.path.join(d, "lot.json"), "w", encoding="utf-8") as f:   # la fiche en dernier : un paquet n'est « pris » qu'une fois complet
            json.dump(x, f, ensure_ascii=False)
        print(ligne(lid))
    if not L and not deja:
        if r.get("vide"):
            fin(10, "FILE VIDE : plus rien à lire.")
        if r.get("pause"):
            fin(11, "FILE EN PAUSE (décision du propriétaire) : réessayer dans 5 minutes.")
        fin(11, "RIEN DE PRÊT pour l'instant : réessayer dans 5 minutes.")


def assemble(lid):
    """Le rendu d'un paquet : ses tranches dans l'ordre ; et les pages qui manquent."""
    x = json.load(open(os.path.join(LOTS, lid, "lot.json"), encoding="utf-8"))
    n = len(x["pages"])
    T = []
    for k, (a, b) in enumerate(tranches(n, taille_de(x)), 1):
        p = os.path.join(RENDUS, lid, "tranche-%d.md" % k)
        if x.get("verif"):                                            # une tranche de vérification ne compte que si son journal cite chacune de ses pages
            try:
                vues = {int(m) for m in JOURNAL_RE.findall(open(os.path.join(RENDUS, lid, "verifie-%d.txt" % k), encoding="utf-8", errors="replace").read())}
            except OSError:
                vues = set()
            if not set(range(a, b + 1)) <= vues:
                continue
        if os.path.exists(p):
            T.append(open(p, encoding="utf-8").read().strip())
    t = "\n\n".join(T) + "\n"
    vues = {int(m) for m in SEC.findall(t)}
    F = {}
    for k, (a, b) in enumerate(tranches(n, taille_de(x)), 1):        # les fiches des documents : une ligne « DOC n | … » par document, gardée si n est bien un début
        D = set(debuts(x, a, b))
        try:
            lignes = open(os.path.join(RENDUS, lid, "fiches-%d.txt" % k), encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        for l in lignes:
            m = FICHE_RE.match(l)
            if m and int(m.group(1)) in D:
                F[int(m.group(1))] = l.strip().strip("`").strip()
    if F and t.strip():
        t += "\n=== fiches ===\n" + "".join(F[i] + "\n" for i in sorted(F))
    return x, t, [i for i in range(1, n + 1) if i not in vues]


def court(L):
    """1-20,23,25-30"""
    out, i = [], 0
    while i < len(L):
        j = i
        while j + 1 < len(L) and L[j + 1] == L[j] + 1:
            j += 1
        out.append(str(L[i]) if i == j else "%d-%d" % (L[i], L[j])); i = j + 1
    return ",".join(out)


def manque(lid):
    if lid not in en_cours():
        fin(1, "paquet inconnu : %s" % lid)
    x, _, M = assemble(lid)
    if not M:
        return print("COMPLET %s" % lid)
    K = tranches_de(len(x["pages"]), M, taille_de(x))
    print("INCOMPLET %s : pages %s ; tranches à refaire %s" % (lid, court(M), ",".join(map(str, K))))


def rendre(tout=False):
    os.makedirs(ENVOYES, exist_ok=True); os.makedirs(PERDUS, exist_ok=True)
    faits = 0
    for lid in en_cours():
        x, t, M = assemble(lid)
        if not t.strip():
            print("SANS RENDU %s : aucune tranche %s dans rendus/%s/" % (lid, "vérifiée (journal verifie-<k>.txt absent)" if x.get("verif") else "écrite", lid))
            continue
        if M and not tout:
            print("INCOMPLET %s : pages %s sans %s ; tranches %s" % (lid, court(M), "vérification" if x.get("verif") else "transcription",
                                                                    ",".join(map(str, tranches_de(len(x["pages"]), M, taille_de(x))))))
            continue
        code, r = appel("POST", "/rendre/" + lid, t.encode("utf-8"), q={"prise": x.get("prise") or ""})
        refusee(code)
        if code == 200:
            with open(os.path.join(ENVOYES, lid + ".md"), "w", encoding="utf-8") as f:
                f.write(t)
            shutil.rmtree(os.path.join(RENDUS, lid), ignore_errors=True)
            shutil.rmtree(os.path.join(LOTS, lid), ignore_errors=True)   # les pages téléchargées ne restent pas
            print("RENDU %s : %d pages %ssur %d, le serveur contrôle" % (lid, len(x["pages"]) - len(M), "vérifiées " if x.get("verif") else "", len(x["pages"])))
            faits += 1
        elif code == 409:
            with open(os.path.join(PERDUS, lid + ".md"), "w", encoding="utf-8") as f:
                f.write(t)
            shutil.rmtree(os.path.join(RENDUS, lid), ignore_errors=True)
            shutil.rmtree(os.path.join(LOTS, lid), ignore_errors=True)
            print("PERDU %s : paquet repris par le serveur (rendu après 3 h)" % lid)
        else:
            print("ÉCHEC %s : %s %s" % (lid, code, (r or {}).get("erreur", "")))
    print("%d paquet(s) rendu(s)" % faits)


def images(lid, de=None, a=None, zoom=False):
    """Les pages en PNG (150 points par pouce) ; zoom : chaque page en deux moitiés agrandies qui se recouvrent, pour l'écriture à la main et les petits caractères."""
    if not ID_RE.match(lid or "") or not os.path.exists(os.path.join(LOTS, lid, "lot.pdf")):
        fin(1, "paquet inconnu : %s" % lid)
    try:
        import fitz
    except Exception:
        try:
            import pymupdf as fitz
        except Exception:
            fin(4, "IMAGES IMPOSSIBLES : PyMuPDF absent (essayer : pip install pymupdf).")
    with fitz.open(os.path.join(LOTS, lid, "lot.pdf")) as d:
        de, a = max(1, de or 1), min(d.page_count, a or d.page_count)
        for i in range(de, a + 1):
            pg = d[i - 1]
            if not zoom:
                pg.get_pixmap(dpi=150).save(os.path.join(LOTS, lid, "page-%03d.png" % i))
                continue
            r = pg.rect; h = r.height
            for nom, y0, y1 in (("haut", 0, 0.54), ("bas", 0.46, 1)):
                pg.get_pixmap(dpi=230, clip=fitz.Rect(r.x0, r.y0 + y0 * h, r.x1, r.y0 + y1 * h)).save(os.path.join(LOTS, lid, "page-%03d-%s.png" % (i, nom)))
        if zoom:
            print("ZOOM %s : pages %d à %d, lots/%s/page-<nnn>-haut.png et page-<nnn>-bas.png (numéros sur trois chiffres)" % (lid, de, a, lid))
        else:
            print("IMAGES %s : pages %d à %d, lots/%s/page-%03d.png ... page-%03d.png" % (lid, de, a, lid, de, a))


def laisser(lid):
    if lid not in en_cours():
        fin(1, "paquet inconnu : %s" % lid)
    shutil.rmtree(os.path.join(RENDUS, lid), ignore_errors=True)
    shutil.rmtree(os.path.join(LOTS, lid), ignore_errors=True)
    print("LAISSÉ %s : rien n'est envoyé, le serveur le redonnera à un autre lecteur" % lid)


def etat():
    code, e = appel("GET", "/etat")
    refusee(code)
    if code != 200:
        fin(1, "etat : refus du serveur (%s)" % code)
    m, Lo = e.get("moi") or {}, e.get("lots") or {}
    v = e.get("verification") or {}
    print("Pages lues : %s ; vérifiées : %s sur %s (%s corrigées par la vérification) ; %s pages vérifiées/h ; paquets prêts : %s" %
          (e.get("pages_lues", e.get("pages_relues", 0)), e.get("pages_relues", 0), (e.get("plan") or {}).get("pages", 0), v.get("corrigees", 0), e.get("par_heure", 0), e.get("prets_maintenant", 0)))
    print("Paquets refusés en entier : %s ; en partie : %s" % (Lo.get("refuses", 0), Lo.get("partiels", 0)))
    print("Cette session (%s) : %s paquets contrôlés, %s pages acceptées, %s pages refusées%s" % (e.get("lecteur"), m.get("lots", 0), m.get("pages", 0), m.get("refusees", 0),
          (" (" + ", ".join("%s %d" % kv for kv in (m.get("motifs") or {}).items()) + ")") if m.get("motifs") else ""))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["guichet"] and len(a) in (2, 3):
        cmd_guichet(a[1], a[2] if len(a) == 3 else None)
    elif a[:1] == ["prendre"]:
        prendre(max(1, min(8, int(a[1]) if len(a) > 1 and a[1].isdigit() else 4)))
    elif a[:1] == ["manque"] and len(a) == 2:
        manque(a[1])
    elif a[:1] == ["rendre"]:
        rendre(tout="--tout" in a)
    elif a[:1] == ["images"] and len(a) in (2, 4, 5) and (len(a) < 5 or a[4] == "zoom"):
        try:
            de, au = (int(a[2]), int(a[3])) if len(a) >= 4 else (None, None)
        except ValueError:
            fin(1, "images : numéros de pages attendus")
        images(a[1], de, au, zoom=len(a) == 5)
    elif a[:1] == ["laisser"] and len(a) == 2:
        laisser(a[1])
    elif a[:1] == ["etat"]:
        etat()
    else:
        fin(1, "usage : python file.py guichet ADRESSE | prendre [N] | manque ID | rendre [--tout] | images ID [DE A] | laisser ID | etat")
