"""Shared normalisation for the Project Rouge register.

parse_date(text)   -> dict(earliest, latest, date_rule, date_parse_ok)
    Handles French (XIIIe siècle (2e moitié), vers 1420), German (15. Jh., 2. Hälfte; um 1420;
    13./14. Jh.), plain years and ranges. Conventions (documented, auditable):
      century N = (N-1)*100+1 .. N*100
      début/Anfang = 1st quarter; milieu/Mitte = years 41-60 of the century; fin/Ende = 4th quarter
      k-e quart / k. Viertel = quarter k; k-e moitié / k. Hälfte = half k; k. Drittel = third k
      vers/um/circa/c./ca. YEAR = YEAR±10; avant/vor Y = Y-50..Y; après/nach Y = Y..Y+50
    Strings without a century (e.g. '3e-4e quart') -> unresolved (no guess).
region_of(text)    -> dict(region, region_rule, matched)
    Regions: GER (German-speaking lands), FRA, LOW (Low Countries), ITA, IBE, BRI, OTHER, UNKNOWN.
    Keyword lists are multilingual (fr/de/en/it/nl). Alsace/Strasbourg -> GER (German-speaking in
    1201-1500, flagged rule 'alsace'); Bohemia/Prague -> OTHER (flagged 'bohemia', NOT GER);
    Lorraine/Metz -> FRA; Liège/Maastricht/Mosan -> LOW; Luxembourg/Echternach -> GER flagged.
    Multiple distinct regions in one string -> 'MULTI' (not sampled).
loc_confidence(text, region) -> high | medium | low | none
period_of(earliest, latest) -> one of the 4 pilot periods if the whole range lies inside it, else None.
"""
import re
import unicodedata

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman(s):
    s = s.upper()
    tot, prev = 0, 0
    for ch in reversed(s):
        v = ROMAN.get(ch, 0)
        tot += -v if v < prev else v
        prev = max(prev, v)
    return tot


def _strip(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _cent_span(c, qual=None):
    a, b = (c - 1) * 100 + 1, c * 100
    if not qual:
        return a, b, "century"
    q = _strip(qual).lower()
    m = re.search(r"(\d)\s*(?:e|er|re|\.)?\s*(?:-|/|et|a|bis)\s*(\d)\s*(?:e|er|\.)?\s*(quart|viertel)", q)
    if m:
        k1, k2 = int(m.group(1)), int(m.group(2))
        return a + 25 * (k1 - 1), a + 25 * k2 - 1, "quarters"
    m = re.search(r"(\d)\s*(?:e|er|re|\.)?\s*(quart|viertel)", q)
    if m:
        k = int(m.group(1))
        return a + 25 * (k - 1), a + 25 * k - 1, "quarter"
    m = re.search(r"(\d)\s*(?:e|er|re|\.)?\s*(moitie|halfte|haelfte|half)", q)
    if m:
        k = int(m.group(1))
        return a + 50 * (k - 1), a + 50 * k - 1, "half"
    m = re.search(r"(\d)\s*(?:e|er|re|\.)?\s*(tiers|drittel|third)", q)
    if m:
        k = int(m.group(1))
        return a + 33 * (k - 1), min(b, a + 33 * k), "third"
    if re.search(r"debut|anfang|early|\bin\.", q):
        return a, a + 24, "early"
    if re.search(r"milieu|mitte|mid", q):
        return a + 40, a + 59, "middle"
    if re.search(r"\bfin\b|ende|late|\bex\.", q):
        return b - 24, b, "late"
    return a, b, "century(qualifier-unparsed)"


def parse_date(text):
    out = {"earliest": None, "latest": None, "date_rule": "", "date_parse_ok": False}
    if text is None:
        return out
    s = _strip(str(text)).strip()
    if not s or s.lower() in ("none", "nan", "s.d.", "sans date"):
        return out
    sl = s.lower()
    # ---- French centuries: XIIIe siècle (qual) / XIIIe-XIVe siècles
    m = re.search(r"\b([IVXLC]+)e?\s*(?:-|–|/|et)\s*([IVXLC]+)e?\s*siecles?", s, re.I)
    if m:
        c1, c2 = roman(m.group(1)), roman(m.group(2))
        out.update(earliest=(c1 - 1) * 100 + 1, latest=c2 * 100, date_rule="fr_century_range", date_parse_ok=True)
        return out
    m = re.search(r"\b([IVXLC]+)e\s*siecle\s*(\(([^)]*)\))?", s, re.I)
    if m:
        c = roman(m.group(1))
        a, b, rule = _cent_span(c, m.group(3))
        out.update(earliest=a, latest=b, date_rule="fr_" + rule, date_parse_ok=True)
        return out
    # ---- German: 13. Jh., 2. Hälfte | 13./14. Jh. | 13. Jh., Ende/14. Jh., Anfang
    m = re.search(r"(\d{1,2})\.\s*jh\.?,?\s*([^/;]*)/\s*(\d{1,2})\.\s*jh\.?,?\s*([^/;]*)", sl)
    if m:
        a, _, _ = _cent_span(int(m.group(1)), m.group(2).strip() or None)
        _, b, _ = _cent_span(int(m.group(3)), m.group(4).strip() or None)
        out.update(earliest=a, latest=b, date_rule="de_century_span", date_parse_ok=True)
        return out
    m = re.search(r"(\d{1,2})\./(\d{1,2})\.\s*jh", sl)
    if m:
        out.update(earliest=(int(m.group(1)) - 1) * 100 + 1, latest=int(m.group(2)) * 100,
                   date_rule="de_century_range", date_parse_ok=True)
        return out
    m = re.search(r"(\d{1,2})\.\s*jh\.?\s*,?\s*(.*)", sl)
    if m:
        a, b, rule = _cent_span(int(m.group(1)), m.group(2).strip() or None)
        out.update(earliest=a, latest=b, date_rule="de_" + rule, date_parse_ok=True)
        return out
    # ---- English Bodleian-style: s. xv / s. xiv ex.
    m = re.search(r"\bs\.\s*([ivxlc]+)\s*(in\.|med\.|ex\.|1|2)?", sl)
    if m:
        qual = {"in.": "anfang", "med.": "mitte", "ex.": "ende", "1": "1. halfte", "2": "2. halfte"}.get(m.group(2) or "", None)
        a, b, rule = _cent_span(roman(m.group(1)), qual)
        out.update(earliest=a, latest=b, date_rule="en_" + rule, date_parse_ok=True)
        return out
    # ---- years
    years = [int(y) for y in re.findall(r"(?<!\d)(\d{3,4})(?!\d)", s) if 400 <= int(y) <= 2100]
    approx = re.search(r"\b(vers|um|circa|ca\.?|c\.|environ|intorno)\b", sl)
    before = re.search(r"\b(avant|vor|before|ante)\b", sl)
    after = re.search(r"\b(apres|nach|after|post)\b", sl)
    if years:
        if len(years) >= 2:
            a, b = min(years[:2]), max(years[:2])
            if approx:
                a, b = a - 10, b + 10
            out.update(earliest=a, latest=b, date_rule="year_range" + ("_approx" if approx else ""),
                       date_parse_ok=True)
        else:
            y = years[0]
            if before:
                out.update(earliest=y - 50, latest=y, date_rule="before_year", date_parse_ok=True)
            elif after:
                out.update(earliest=y, latest=y + 50, date_rule="after_year", date_parse_ok=True)
            elif approx:
                out.update(earliest=y - 10, latest=y + 10, date_rule="approx_year", date_parse_ok=True)
            else:
                out.update(earliest=y, latest=y, date_rule="year", date_parse_ok=True)
        return out
    out["date_rule"] = "unresolved"
    return out


PERIODS = [("1201-1300", 1201, 1300), ("1301-1400", 1301, 1400), ("1401-1450", 1401, 1450),
           ("1451-1500", 1451, 1500)]


def period_of(e, l):
    if e is None or l is None:
        return None
    for name, a, b in PERIODS:
        if e >= a and l <= b:
            return name
    return None


def overlapping_periods(e, l):
    if e is None or l is None:
        return []
    return [n for n, a, b in PERIODS if e <= b and l >= a]


# ------------------------------------------------------------------ regions
R = {
    "GER": [r"allemagne", r"deutschland", r"\bgerman", r"allemand", r"germania", r"\bgermany",
            r"bayern", r"baviere", r"bavaria", r"schwaben", r"souabe", r"swabia", r"franken", r"franconi",
            r"sachsen", r"saxe", r"saxony", r"niedersachsen", r"westfalen", r"westphal", r"rheinland", r"rhenan",
            r"rhenish", r"\brhein", r"\bthuringen", r"thuringia", r"hessen", r"\bhesse", r"elsass", r"alsace",
            r"osterreich", r"autriche", r"austria", r"\btirol", r"tyrol", r"steiermark", r"karnten", r"salzburg",
            r"\bwien\b", r"vienne \(autriche", r"vienna", r"\bschweiz", r"helvet",
            r"koln", r"cologne", r"mainz", r"mayence", r"trier", r"treves", r"regensburg", r"ratisbonne",
            r"nurnberg", r"nuremberg", r"augsburg", r"augsbourg", r"munchen", r"munich", r"freising", r"bamberg",
            r"wurzburg", r"erfurt", r"hildesheim", r"braunschweig", r"lubeck", r"hamburg", r"bremen",
            r"magdeburg", r"halberstadt", r"goslar", r"fulda", r"konstanz", r"constance", r"basel", r"bale\b",
            r"zurich", r"st\.? ?gall", r"saint-gall", r"einsiedeln", r"engelberg", r"strassburg", r"strasbourg",
            r"strassburg", r"tegernsee", r"benediktbeuern", r"schaftlarn", r"aldersbach", r"windberg",
            r"weingarten", r"kaisheim", r"pruefening", r"prufening", r"weissenburg", r"wissembourg",
            r"heidelberg", r"speyer", r"spire", r"worms", r"eichstatt", r"passau", r"ulm\b", r"esslingen",
            r"lambach", r"admont", r"melk", r"klosterneuburg", r"seckau", r"bodensee", r"oberrhein",
            r"niederrhein", r"mittelrhein", r"echternach", r"luxemb", r"suddeutsch", r"norddeutsch",
            r"westdeutsch", r"mitteldeutsch", r"sudwestdeutsch", r"ostdeutsch", r"oberdeutsch", r"\bdeutsch",
            r"duesseldorf", r"dusseldorf", r"munster", r"paderborn", r"corvey", r"lunebourg", r"luneburg",
            r"wolfenbuttel", r"leipzig", r"dresden", r"zwettl", r"heiligenkreuz", r"kremsmunster"],
    "FRA": [r"\bfrance\b", r"frankreich", r"\bfrench\b", r"francia", r"francais", r"nordfrankreich",
            r"\bparis\b", r"normand", r"picardi", r"champagne", r"bourgogne", r"burgund", r"burgundy",
            r"lorraine", r"lothring", r"\bmetz\b", r"rouen", r"tours\b", r"bourges", r"avignon", r"limoges",
            r"moissac", r"cluny", r"corbie", r"fecamp", r"saint-denis", r"amiens", r"arras", r"artois",
            r"lyon", r"toulouse", r"languedoc", r"provence", r"poitiers", r"angers", r"anjou", r"orleans",
            r"chartres", r"reims", r"laon", r"troyes", r"bretagne", r"brittany", r"aquitaine", r"gascogne",
            r"saint-omer", r"cambrai", r"cambray", r"valenciennes", r"\blille\b", r"douai", r"besancon",
            r"dijon", r"sens\b", r"auxerre", r"clairvaux", r"citeaux", r"montpellier", r"nordfrankr",
            r"sudfrankr", r"westfrankr", r"ostfrankr", r"\bfranzos"],
    "LOW": [r"pays-bas", r"niederland", r"netherland", r"\bnederland", r"\bdutch\b", r"hollan", r"flandre",
            r"flander", r"vlaander", r"brabant", r"belgique", r"belgien", r"belgium", r"bruges", r"brugge",
            r"gand\b", r"\bgent\b", r"ghent", r"bruxelles", r"brussel", r"tournai", r"doornik", r"liege",
            r"luttich", r"maastricht", r"utrecht", r"delft", r"haarlem", r"leiden", r"deventer", r"zwolle",
            r"\bmosan", r"maasland", r"hainaut", r"hennegau", r"limburg", r"gelder", r"anvers", r"antwerp",
            r"mechelen", r"malines", r"louvain", r"leuven", r"\bneerland", r"\bflemish", r"flamand",
            r"\bflam"],
    "ITA": [r"itali", r"\bitaly", r"oberitalien", r"norditalien", r"\bitalien", r"lombard", r"venet",
            r"venise", r"venedig", r"venezia", r"venice", r"florence", r"firenze", r"florenz", r"toscan",
            r"tuscan", r"bologn", r"padoue", r"padova", r"padua", r"milan", r"milano", r"mailand", r"naples",
            r"napoli", r"neapel", r"rome\b", r"\broma\b", r"\brom\b", r"genes", r"genova", r"genua", r"genoa",
            r"pavie", r"pavia", r"ferrar", r"siena", r"sienne", r"perugia", r"umbri", r"verona", r"verone",
            r"mantou", r"mantova", r"sicil", r"emilia", r"piemont", r"liguri", r"marche", r"abruzz", r"campani",
            r"puglia", r"pouilles", r"calabr", r"sardegn", r"sardaigne", r"montecassino", r"mont-cassin",
            r"assisi", r"assise", r"pisa\b", r"pise", r"lucca", r"modena", r"parma", r"cremona", r"brescia",
            r"bergamo", r"vicenza", r"treviso", r"rimini", r"urbino", r"arezzo", r"friuli", r"trento", r"trentin"],
    "IBE": [r"espagne", r"spanien", r"\bspain", r"spanish", r"espana", r"castill", r"kastil", r"catalo",
            r"katalon", r"aragon", r"navarr", r"leon\b", r"galic", r"valenc", r"sevill", r"toled", r"burgos",
            r"barcelon", r"portugal", r"portug", r"lisbo", r"lisbonne", r"silos", r"majorque", r"mallorca",
            r"iberi", r"hispan", r"andalus"],
    "BRI": [r"angleterre", r"england", r"\benglish\b", r"inghilterra", r"engl\.", r"britain", r"britann",
            r"grande-bretagne", r"scotland", r"ecosse", r"schottland", r"wales", r"pays de galles", r"london",
            r"londres", r"oxford", r"cambridge", r"canterbury", r"cantorb", r"winchester", r"york\b",
            r"durham", r"norwich", r"st albans", r"saint-albans", r"salisbury", r"worcester", r"exeter",
            r"lincoln", r"bury st", r"westminster", r"east anglia", r"sudengland", r"sudenglan",
            r"nordengland", r"\banglo"],
    "BOHEMIA": [r"bohem", r"bohm", r"prag", r"prague", r"praha", r"morav", r"mahren", r"czech", r"tschech"],
    "OTHER": [r"egypt", r"egypte", r"ethiop", r"iran", r"perse", r"turquie", r"turkey", r"constantinople",
              r"byzan", r"armeni", r"syri", r"inde\b", r"india", r"japon", r"chine", r"maghreb", r"\bmaroc",
              r"hongrie", r"ungarn", r"hungar", r"pologne", r"polen", r"poland", r"silesi", r"schlesien",
              r"danemark", r"daenemark", r"denmark", r"suede", r"schweden", r"sweden", r"norv", r"norway",
              r"irlande", r"ireland", r"irland", r"grece", r"griechen", r"greece", r"russ", r"serbi", r"croat",
              r"dalmat", r"chypre", r"cyprus", r"jerusalem", r"palestin", r"acre\b", r"mexi", r"georgi"],
}
# Swiss francophone towns override 'schweiz' (rare in this period); kept simple and documented.
RC = {k: [re.compile(p) for p in v] for k, v in R.items()}
HEDGE = re.compile(r"\?|vermutl|wahrscheinl|moglicherw|probabl|\bprob\.|possibl|peut-etre|presunt|forse|perhaps|"
                   r"\bou\b|\boder\b|\bor\b|\bo\b|/|attribu|zugeschr|suppos|incertain|unsicher|uncertain|"
                   r"vielleicht|eventuell|\bevtl|\bwohl\b|appearance|in part|teilweise|according to|nach ansicht|"
                   r"\blikely\b|\bsans doute|\bforse\b")  # extended 2026-12-01 after 70-string audit
COUNTRY_LEVEL = re.compile(r"^\s*(france|allemagne|italie|espagne|angleterre|deutschland|frankreich|italien|"
                           r"england|spanien|niederlande|pays-bas|belgique|flandre|flandern|germany|italy|"
                           r"spain|netherlands|french|german|italian|english|spanish|flemish|dutch)\s*$")


def region_of(text):
    if text is None:
        return {"region": "UNKNOWN", "region_rule": "missing", "matched": ""}
    s = _strip(str(text)).lower()
    if not s.strip() or s.strip() in ("none", "nan", "origine inconnue", "unbekannt", "unknown", "?"):
        return {"region": "UNKNOWN", "region_rule": "missing", "matched": ""}
    hits = {}
    for reg, pats in RC.items():
        for p in pats:
            m = p.search(s)
            if m:
                hits.setdefault(reg, m.group(0))
                break
    rule = ""
    if "GER" in hits and re.search(r"alsace|elsass|strasbourg|strassburg|wissembourg|weissenburg", s):
        rule = "alsace->GER"
        hits.pop("FRA", None)
    if "GER" in hits and re.search(r"luxemb|echternach", s):
        rule = (rule + ";" if rule else "") + "luxembourg->GER(flag)"
    regs = sorted(hits)
    if not regs:
        return {"region": "UNKNOWN", "region_rule": "no_keyword", "matched": ""}
    if len(regs) > 1:
        return {"region": "MULTI", "region_rule": "multiple:" + ",".join(regs), "matched": str(hits)}
    reg = regs[0]
    if reg == "BOHEMIA":
        return {"region": "OTHER", "region_rule": "bohemia(not GER)", "matched": hits[reg]}
    return {"region": reg, "region_rule": rule or "keyword", "matched": hits[reg]}


def loc_confidence(text, region):
    if region in ("UNKNOWN",) or text is None:
        return "none"
    s = _strip(str(text)).lower()
    if HEDGE.search(s) or region == "MULTI":
        return "low"
    if COUNTRY_LEVEL.search(s):
        return "medium"
    return "high"


if __name__ == "__main__":
    tests = ["XIIIe siècle (2e moitié)", "XVe siècle (3e quart)", "XIIIe-XIVe siècles", "15. Jh., 2. Hälfte",
             "13./14. Jh.", "13. Jh., Ende/14. Jh., Anfang", "um 1420", "Vers 1470-1480", "1435", "3e-4e quart",
             "s. xv ex.", "1401-1450", "XIVe siècle (début)", "14. Jh., 1. Viertel", "15. Jh., 2. Drittel"]
    for t in tests:
        d = parse_date(t)
        print(f"{t:35s} -> {d['earliest']}-{d['latest']} {d['date_rule']} period={period_of(d['earliest'], d['latest'])}")
    for t in ["Regensburg (?)", "Nordfrankreich (?) / Südengland (?)", "Strasbourg (France)", "Bruges (Belgique)",
              "Prag", "Paris (France)", "Oberitalien / Bologna (?)", "Catalogne", "Italian, Florence",
              "Angleterre", "Origine inconnue", "Trèves (Allemagne)", "Echternach (Luxembourg)", "Cambray"]:
        r = region_of(t)
        print(f"{t:40s} -> {r['region']:8s} {r['region_rule']:28s} conf={loc_confidence(t, r['region'])}")
