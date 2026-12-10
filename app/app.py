#!/usr/bin/env python3


import datetime
import html
import json
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.dom import minidom
from xml.sax.handler import ContentHandler
import xml.sax

import threading

import openpyxl
from lxml import etree
from saxonche import PySaxonProcessor  

BASE_DIR = Path(__file__).resolve().parent.parent

EXCEL_PATH = next(BASE_DIR.glob("Projet_SW_2026-Donnees_collectees_*.xlsx"),
                  BASE_DIR / "Projet_SW_2026-Donnees_collectees.xlsx")
XML_PATH = BASE_DIR / "xml_xsd_xsl" / "offres.xml"
XSD_PATH = BASE_DIR / "xml_xsd_xsl" / "offres.xsd"
XSL_PATH = BASE_DIR / "xml_xsd_xsl" / "offres.xsl"
XQ_DIR = BASE_DIR / "requetes"
TEMPLATE_PATH = Path(__file__).resolve().parent / "templates" / "index.html"

XML_TAGS = [
    "Source",
    "Lien_de_l_offre",
    "Date_de_publication",
    "Titre_original",
    "Titre_en_anglais",
    "Entreprise",
    "Pays",
    "Niveau",
    "Experience_minimale_annees",
    "Activites_principales",
    "Competences_techniques",
    "Technologies_et_outils",
    "Certifications",
    "Niveau_EQF_minimum",
    "Domaine_d_etudes_ISCED_F",
    "Occupation_ESCO",
    "Type_de_correspondance_SKOS",
    "Mode_de_travail",
]

ALLOWED_NIVEAUX = ["junior", "intermédiaire", "senior"]
ALLOWED_EQF = [
    "EQF Level 5 - Short cycle within or linked to the first cycle (undergraduate)",
    "EQF Level 6 - First cycle – Bachelor",
    "EQF Level 7 - Second cycle – Master",
    "EQF Level 8 - Third cycle – Doctorate",
]
ALLOWED_SKOS = [
    "skos:exactMatch",
    "skos:closeMatch",
    "skos:broadMatch",
    "skos:narrowMatch",
    "skos:relatedMatch",
]
TECH_OPTIONS = [
    "Python", "PyTorch", "LangChain", "LangGraph", "Docker", "Kubernetes",
    "FastAPI", "PostgreSQL", "SQL", "OpenAI API", "Anthropic API", "Azure OpenAI",
    "AWS Bedrock", "Git", "CUDA", "vLLM"
]


def format_date_iso(val):
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    if "/" in s:
        parts = s.split("/")
        if len(parts) == 3:
            return f"{parts[2]}-{parts[1].zfill(2)}-{parts[0].zfill(2)}"
    return s


def generate_xml_from_excel(excel_path: Path = EXCEL_PATH, xml_path: Path = XML_PATH) -> int:
    wb = openpyxl.load_workbook(excel_path)
    ws = wb["Données collectées"]

    doc = minidom.Document()
    root = doc.createElement("offres")
    root.setAttribute("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")
    root.setAttribute("xsi:noNamespaceSchemaLocation", "offres.xsd")
    doc.appendChild(root)

    count = 0
    for r in range(3, ws.max_row + 1):
        oid = ws.cell(r, 1).value
        if not oid:
            continue
        offre_el = doc.createElement("offre")
        offre_el.setAttribute("id", str(oid).strip())
        for col_idx, tag in enumerate(XML_TAGS, start=2):
            raw_val = ws.cell(r, col_idx).value
            if tag == "Date_de_publication":
                val_str = format_date_iso(raw_val)
            elif tag == "Experience_minimale_annees":
                s_val = str(raw_val).strip() if raw_val is not None else "Non précisé"
                if s_val.endswith(".0"):
                    s_val = s_val[:-2]
                val_str = s_val
            else:
                val_str = str(raw_val).strip() if raw_val is not None else "Non précisé"
            el = doc.createElement(tag)
            el.appendChild(doc.createTextNode(val_str))
            offre_el.appendChild(el)
        root.appendChild(offre_el)
        count += 1

    pretty = doc.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")
    lines = [ln for ln in pretty.splitlines() if ln.strip()]
    xml_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return count


def validate_xml_xsd(xml_path: Path = XML_PATH, xsd_path: Path = XSD_PATH) -> tuple[bool, list[str]]:
    schema = etree.XMLSchema(etree.parse(str(xsd_path)))
    xml_doc = etree.parse(str(xml_path))
    ok = schema.validate(xml_doc)
    errs = [str(e) for e in schema.error_log]
    return ok, errs


def load_offers_dom(xml_path: Path = XML_PATH) -> list[dict]:
    dom_tree = minidom.parse(str(xml_path))
    items = []
    for node in dom_tree.getElementsByTagName("offre"):
        d = {"id": node.getAttribute("id")}
        for tag in XML_TAGS:
            els = node.getElementsByTagName(tag)
            d[tag] = els[0].firstChild.nodeValue if els and els[0].firstChild else ""
        items.append(d)
    return items


class OfferSAXHandler(ContentHandler):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None
        self.tag = None
        self.buf = []

    def startElement(self, name, attrs):
        if name == "offre":
            self.current = {"id": attrs.get("id", "")}
        elif self.current is not None and name in XML_TAGS:
            self.tag = name
            self.buf = []

    def characters(self, content):
        if self.tag is not None:
            self.buf.append(content)

    def endElement(self, name):
        if self.current is not None and name == self.tag:
            self.current[self.tag] = "".join(self.buf).strip()
            self.tag = None
            self.buf = []
        elif name == "offre" and self.current is not None:
            self.items.append(self.current)
            self.current = None


def load_offers_sax(xml_path: Path = XML_PATH) -> list[dict]:
    handler = OfferSAXHandler()
    xml.sax.parse(str(xml_path), handler)
    return handler.items


def offers_to_xml_tree(offers: list[dict]) -> etree._ElementTree:
    """Reconstruit un arbre XML à partir de la liste des offres en mémoire."""
    root = etree.Element("offres")
    for o in offers:
        el = etree.SubElement(root, "offre", id=o.get("id", ""))
        for tag in XML_TAGS:
            etree.SubElement(el, tag).text = o.get(tag, "")
    return etree.ElementTree(root)


def render_xsl_html(offers: list[dict] | None = None, xsl_path: Path = XSL_PATH) -> str:
    """8. Lit d'abord la liste en mémoire (DOM), puis l'affiche avec XSL."""
    if offers is None:
        offers = load_offers_dom()
    transform = etree.XSLT(etree.parse(str(xsl_path)))
    return str(transform(offers_to_xml_tree(offers)))



_SAXON = PySaxonProcessor(license=False)
_SAXON_LOCK = threading.Lock()


def run_xquery(xq_name: str, **params) -> etree._Element:
    """Exécute requetes/<xq_name>.xq et renvoie la racine XML du résultat."""
    xq_file = XQ_DIR / f"{xq_name}.xq"
    with _SAXON_LOCK:
        xq = _SAXON.new_xquery_processor()
        xq.set_query_base_uri(XQ_DIR.as_uri() + "/")
        xq.set_parameter("src", _SAXON.make_string_value(XML_PATH.as_uri()))
        for name, value in params.items():
            if isinstance(value, int):
                xq.set_parameter(name, _SAXON.make_integer_value(value))
            else:
                xq.set_parameter(name, _SAXON.make_string_value(str(value)))
        xq.set_query_file(str(xq_file))
        result = xq.run_query_to_string()
        if result is None:
            raise RuntimeError(f"Erreur XQuery ({xq_file.name}) : {xq.error_message}")
    return etree.fromstring(result.encode("utf-8"))


def _offer_fields(n: etree._Element, fields: list[str]) -> dict:
    d = {"id": n.get("id")}
    for f in fields:
        d[f] = (n.findtext(f) or "").strip()
    return d


def xpath_offer_by_id(offer_id: str) -> dict | None:
    """9. requetes/q04_details_offre.xq"""
    res = run_xquery("q04_details_offre", id=offer_id.strip())
    n = res.find("offre")
    return _offer_fields(n, XML_TAGS) if n is not None else None


EQF_RANK = {label: int(label.split(" ")[2]) for label in ALLOWED_EQF}  


def xpath_filter_eqf(min_eqf: str) -> list[dict]:
    """6. requetes/q02_filtre_eqf.xq"""
    threshold = EQF_RANK.get(min_eqf, 6)
    res = run_xquery("q02_filtre_eqf", eqfMin=threshold)
    fields = ["Entreprise", "Titre_original", "Pays", "Niveau",
              "Niveau_EQF_minimum", "Experience_minimale_annees"]
    return [_offer_fields(n, fields) for n in res.findall("offre")]


def xpath_filter_tech(tech: str) -> list[dict]:
    """10. requetes/q05_filtre_technologie.xq (tech choisie parmi TECH_OPTIONS)"""
    if tech not in TECH_OPTIONS:
        return []
    res = run_xquery("q05_filtre_technologie", tech=tech)
    fields = ["Entreprise", "Titre_original", "Pays", "Niveau", "Technologies_et_outils"]
    return [_offer_fields(n, fields) for n in res.findall("offre")]


def xpath_multi_criteria_sorted(pays: str, niveau: str, tech: str) -> list[dict]:
    """7. requetes/q03_multi_criteres.xq (filtre ET tri faits en XQuery)"""
    res = run_xquery("q03_multi_criteres", pays=pays, niveau=niveau, tech=tech)
    fields = ["Entreprise", "Titre_original", "Pays", "Niveau",
              "Experience_minimale_annees", "Technologies_et_outils"]
    out = []
    for n in res.findall("offre"):
        d = _offer_fields(n, fields)
        d["matched_criteria"] = int(n.get("criteres", "0"))
        out.append(d)
    return out


def compute_statistics() -> dict:
    """5. requetes/q01_statistiques.xq : toutes les statistiques sont calculées en XQuery."""
    res = run_xquery("q01_statistiques")
    return {
        "total_offers": int(res.get("total", "0")),
        "by_country": {i.get("nom"): int(i.get("nb")) for i in res.find("pays")},
        "avg_experience_by_level": {n.get("nom"): float(n.get("moyenne"))
                                    for n in res.find("experience_par_niveau")},
        "top_technologies": [[i.get("nom"), int(i.get("nb"))] for i in res.find("technologies")],
        "top_competences": [[i.get("nom"), int(i.get("nb"))] for i in res.find("competences")],
    }


def add_offer_validated(payload: dict, xml_path: Path = XML_PATH, xsd_path: Path = XSD_PATH) -> tuple[bool, str]:
    offer_id = (payload.get("id") or "").strip()
    if not re.match(r"^[A-Za-z][A-Za-z0-9_-]{0,19}$", offer_id):
        return False, "ID invalide (doit commencer par une lettre, ex. O51)."

    niveau = (payload.get("Niveau") or "").strip()
    if niveau not in ALLOWED_NIVEAUX:
        return False, f"Niveau non autorisé. Valeurs permises : {', '.join(ALLOWED_NIVEAUX)}."

    eqf = (payload.get("Niveau_EQF_minimum") or "").strip()
    if eqf not in ALLOWED_EQF:
        return False, "Niveau EQF minimum non autorisé."

    skos = (payload.get("Type_de_correspondance_SKOS") or "").strip()
    if skos not in ALLOWED_SKOS:
        return False, "Type de correspondance SKOS non autorisé."

    exp_val = (payload.get("Experience_minimale_annees") or "").strip()
    if exp_val != "Non précisé":
        if not re.match(r"^\d+$", exp_val) or int(exp_val) > 30:
            return False, "Expérience minimale invalide (entier 0..30 ou 'Non précisé')."

    date_val = (payload.get("Date_de_publication") or "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_val):
        return False, "Date de publication invalide (format attendu : AAAA-MM-JJ)."

    required_non_empty = ["Entreprise", "Pays", "Titre_original", "Competences_techniques", "Technologies_et_outils"]
    for f in required_non_empty:
        if not (payload.get(f) or "").strip():
            return False, f"Le champ obligatoire '{f}' est vide."

    dom_tree = minidom.parse(str(xml_path))
    root = dom_tree.documentElement
    for existing in root.getElementsByTagName("offre"):
        if existing.getAttribute("id") == offer_id:
            return False, f"L'identifiant '{offer_id}' existe déjà dans offres.xml."

    offre_el = dom_tree.createElement("offre")
    offre_el.setAttribute("id", offer_id)

    defaults = {
        "Source": "Formulaire Web",
        "Lien_de_l_offre": "https://example.org/offre",
        "Titre_en_anglais": (payload.get("Titre_original") or "").strip(),
        "Activites_principales": "développement et déploiement de solutions IA",
        "Certifications": "Aucune",
        "Domaine_d_etudes_ISCED_F": "0613 – Software and applications development and analysis",
        "Occupation_ESCO": "2511.11 – artificial intelligence engineer",
        "Mode_de_travail": "hybride",
    }

    for tag in XML_TAGS:
        val = (payload.get(tag) or "").strip() or defaults.get(tag, "Non précisé")
        el = dom_tree.createElement(tag)
        el.appendChild(dom_tree.createTextNode(val))
        offre_el.appendChild(el)

    root.appendChild(offre_el)
    pretty = dom_tree.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")
    lines = [ln for ln in pretty.splitlines() if ln.strip()]
    backup_xml = xml_path.read_text(encoding="utf-8")
    xml_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok, errs = validate_xml_xsd(xml_path, xsd_path)
    if not ok:
        xml_path.write_text(backup_xml, encoding="utf-8")
        return False, f"Échec de validation XSD : {errs[0] if errs else 'erreur inconnue'}"

    return True, f"Offre '{offer_id}' ajoutée en mémoire et enregistrée avec succès dans offres.xml (validée XSD)."


class AppHandler(BaseHTTPRequestHandler):
    def _send_html(self, content: str, status: int = 200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, obj: dict, status: int = 200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/":
            html_tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
            self._send_html(html_tpl)
            return

        if parsed.path == "/api/state":
            offers_dom = load_offers_dom()
            offers_sax = load_offers_sax()
            valid, errs = validate_xml_xsd()
            stats = compute_statistics() 
            countries = sorted({o["Pays"] for o in offers_dom if o.get("Pays")})
            offer_ids = [o["id"] for o in offers_dom]
            self._send_json({
                "dom_count": len(offers_dom),
                "sax_count": len(offers_sax),
                "xsd_valid": valid,
                "xsd_errors": errs,
                "stats": stats,
                "countries": countries,
                "offer_ids": offer_ids,
                "tech_options": TECH_OPTIONS,
                "eqf_options": ALLOWED_EQF,
                "skos_options": ALLOWED_SKOS,
            })
            return

        if parsed.path == "/api/xsl-table":
            table_html = render_xsl_html()
            self._send_json({"html": table_html})
            return

        if parsed.path == "/api/offer":
            oid = (qs.get("id", [""])[0]).strip()
            detail = xpath_offer_by_id(oid)
            if not detail:
                self._send_json({"error": "Offre introuvable"}, status=404)
            else:
                self._send_json({"offer": detail})
            return

        if parsed.path == "/api/filter-eqf":
            eqf = (qs.get("eqf", [""])[0]).strip()
            self._send_json({"results": xpath_filter_eqf(eqf)})
            return

        if parsed.path == "/api/filter-tech":
            tech = (qs.get("tech", [""])[0]).strip()
            self._send_json({"results": xpath_filter_tech(tech)})
            return

        if parsed.path == "/api/multi-filter":
            pays = (qs.get("pays", [""])[0]).strip()
            niveau = (qs.get("niveau", [""])[0]).strip()
            tech = (qs.get("tech", [""])[0]).strip()
            self._send_json({"results": xpath_multi_criteria_sorted(pays, niveau, tech)})
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"

        if parsed.path == "/api/regenerate-xml":
            n = generate_xml_from_excel()
            ok, errs = validate_xml_xsd()
            self._send_json({"count": n, "xsd_valid": ok, "errors": errs})
            return

        if parsed.path == "/api/add-offer":
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                self._send_json({"ok": False, "message": "JSON invalide."}, status=400)
                return
            ok, msg = add_offer_validated(payload)
            self._send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
            return

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    if not XML_PATH.exists():
        generate_xml_from_excel()
    server = ThreadingHTTPServer(("127.0.0.1", 8080), AppHandler)
    print("Serveur démarré sur http://127.0.0.1:8080 (Ctrl+C pour arrêter)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur.")
