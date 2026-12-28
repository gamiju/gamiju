#!/usr/bin/env python3
"""
Gamiju 90+ (Classique + Away + Extension Coupe du Monde)
Script de Double Fact-Checking Automatique (Wikidata + Wikipedia FR)
====================================================================
- Aucun thème `mode_maj == "fige"` n'est jamais modifié.
- Pour les thèmes `auto` couverts par le double contrôle, une nouvelle réponse
  n'est ajoutée que si Source A (Wikidata SPARQL) ET Source B (Wikipedia FR)
  sont d'accord (2/2). Toute divergence est bloquée dans FACTCHECK_REPORT.md.
- Fonctionne uniquement avec la bibliothèque standard Python (0 dépendance pip).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "Gamiju90PlusFactChecker/2.0 (https://gamiju.com; contact@gamiju.com)"
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
WIKIPEDIA_FR_API_URL = "https://fr.wikipedia.org/w/api.php"

# Règles de double contrôle indexées par ID de carte (couvre les 3 jeux)
DOUBLE_CHECK_RULES: dict[str, dict[str, Any]] = {
    # 90+ Classique
    "90p-018": {"label": "90+ #18 Palmarès Liga", "type": "competition_winners", "wikidata_qid": "Q324867", "wiki_fr_title": "Championnat d'Espagne de football"},
    "90p-019": {"label": "90+ #19 Palmarès Bundesliga", "type": "competition_winners", "wikidata_qid": "Q82595", "wiki_fr_title": "Championnat d'Allemagne de football"},
    "90p-020": {"label": "90+ #20 Palmarès Ligue 1", "type": "competition_winners", "wikidata_qid": "Q13394", "wiki_fr_title": "Championnat de France de football"},
    "90p-021": {"label": "90+ #21 Palmarès Serie A", "type": "competition_winners", "wikidata_qid": "Q15804", "wiki_fr_title": "Championnat d'Italie de football"},
    "90p-022": {"label": "90+ #22 Palmarès Premier League", "type": "competition_winners", "wikidata_qid": "Q9448", "wiki_fr_title": "Championnat d'Angleterre de football"},
    "90p-065": {"label": "90+ #65 Sélectionneurs EdF", "type": "team_coaches", "wikidata_qid": "Q47774", "wiki_fr_title": "Liste des sélectionneurs de l'équipe de France de football"},
    "90p-084": {"label": "90+ #84 Palmarès Europa League", "type": "competition_winners", "wikidata_qid": "Q18760", "wiki_fr_title": "Ligue Europa"},
    "90p-097": {"label": "90+ #97 Palmarès Euro", "type": "competition_winners", "wikidata_qid": "Q260858", "wiki_fr_title": "Championnat d'Europe de football"},
    "90p-098": {"label": "90+ #98 Palmarès CAN", "type": "competition_winners", "wikidata_qid": "Q83145", "wiki_fr_title": "Coupe d'Afrique des nations de football"},
    "90p-099": {"label": "90+ #99 Palmarès Copa América", "type": "competition_winners", "wikidata_qid": "Q48786", "wiki_fr_title": "Copa América"},
    "90p-112": {"label": "90+ #112 Ballon d'Or", "type": "award_winners", "wikidata_qid": "Q166177", "wiki_fr_title": "Ballon d'or"},
    "90p-113": {"label": "90+ #113 Golden Boy", "type": "award_winners", "wikidata_qid": "Q507443", "wiki_fr_title": "Golden Boy (football)"},
    "90p-114": {"label": "90+ #114 Joueur Africain", "type": "award_winners", "wikidata_qid": "Q218106", "wiki_fr_title": "Joueur africain de l'année"},
    # 90+ Édition Away
    "away-005": {"label": "Away #5 Palmarès Liga", "type": "competition_winners", "wikidata_qid": "Q324867", "wiki_fr_title": "Championnat d'Espagne de football"},
    "away-006": {"label": "Away #6 Palmarès Ligue 1", "type": "competition_winners", "wikidata_qid": "Q13394", "wiki_fr_title": "Championnat de France de football"},
    "away-007": {"label": "Away #7 Palmarès Premier League", "type": "competition_winners", "wikidata_qid": "Q9448", "wiki_fr_title": "Championnat d'Angleterre de football"},
    "away-008": {"label": "Away #8 Palmarès Ligue des Champions", "type": "competition_winners", "wikidata_qid": "Q18756", "wiki_fr_title": "Ligue des champions de l'UEFA"},
    "away-011": {"label": "Away #11 Ballon d'Or", "type": "award_winners", "wikidata_qid": "Q166177", "wiki_fr_title": "Ballon d'or"},
    "away-020": {"label": "Away #20 Palmarès Euro", "type": "competition_winners", "wikidata_qid": "Q260858", "wiki_fr_title": "Championnat d'Europe de football"},
    "away-035": {"label": "Away #35 Sélectionneurs EdF", "type": "team_coaches", "wikidata_qid": "Q47774", "wiki_fr_title": "Liste des sélectionneurs de l'équipe de France de football"},
    "away-039": {"label": "Away #39 Golden Boy", "type": "award_winners", "wikidata_qid": "Q507443", "wiki_fr_title": "Golden Boy (football)"},
    "away-040": {"label": "Away #40 Ballon d'Or Africain", "type": "award_winners", "wikidata_qid": "Q218106", "wiki_fr_title": "Joueur africain de l'année"},
    "away-054": {"label": "Away #54 Palmarès CAN", "type": "competition_winners", "wikidata_qid": "Q83145", "wiki_fr_title": "Coupe d'Afrique des nations de football"},
    "away-055": {"label": "Away #55 Palmarès Copa América", "type": "competition_winners", "wikidata_qid": "Q48786", "wiki_fr_title": "Copa América"},
    "away-070": {"label": "Away #70 Palmarès Europa League", "type": "competition_winners", "wikidata_qid": "Q18760", "wiki_fr_title": "Ligue Europa"},
    # Extension Coupe du Monde
    "cdm-001": {"label": "Ext. CdM #1 Vainqueurs Coupe du Monde", "type": "competition_winners", "wikidata_qid": "Q19317", "wiki_fr_title": "Coupe du monde de football"},
}

ALLOW_REPEAT_IDS = {
    "90p-049", "90p-050", "90p-051", "90p-052", "90p-053",
    "away-023", "away-030", "away-031", "away-041", "away-048", "away-049", "away-065", "away-066",
    "cdm-011", "cdm-012", "cdm-014", "cdm-016",
}


def normalize(text: str) -> str:
    s = unicodedata.normalize("NFD", text or "")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def base_entity_name(answer_text: str) -> str:
    return re.split(r"\s*[\(—–:]", answer_text)[0].strip()


def http_get_json(url: str, timeout: int = 25) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_wikidata_candidates(rule: dict[str, Any], min_year: int = 2024) -> list[tuple[str, str]]:
    qid, rtype = rule["wikidata_qid"], rule["type"]
    if rtype == "award_winners":
        sparql = f"""
        SELECT DISTINCT ?itemLabel (YEAR(?date) AS ?year) WHERE {{
          ?item p:P166 ?stmt . ?stmt ps:P166 wd:{qid} . ?stmt pq:P585 ?date .
          FILTER(YEAR(?date) >= {min_year})
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
        }} ORDER BY DESC(?year) LIMIT 25"""
    elif rtype == "competition_winners":
        sparql = f"""
        SELECT DISTINCT ?itemLabel (YEAR(?date) AS ?year) WHERE {{
          ?edition wdt:P3450 wd:{qid} ; wdt:P1346 ?item .
          OPTIONAL {{ ?edition wdt:P585 ?d1 . }} OPTIONAL {{ ?edition wdt:P582 ?d2 . }}
          BIND(COALESCE(?d1, ?d2) AS ?date)
          FILTER(BOUND(?date) && YEAR(?date) >= {min_year})
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
        }} ORDER BY DESC(?year) LIMIT 25"""
    elif rtype == "team_coaches":
        sparql = f"""
        SELECT DISTINCT ?itemLabel (YEAR(?start) AS ?year) WHERE {{
          wd:{qid} p:P286 ?stmt . ?stmt ps:P286 ?item . ?stmt pq:P580 ?start .
          FILTER(YEAR(?start) >= {min_year})
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
        }} ORDER BY DESC(?year) LIMIT 15"""
    else:
        return []

    data = http_get_json(f"{WIKIDATA_SPARQL_URL}?format=json&query={urllib.parse.quote(sparql)}")
    out: list[tuple[str, str]] = []
    for b in data.get("results", {}).get("bindings", []):
        label = b.get("itemLabel", {}).get("value", "").strip()
        year = b.get("year", {}).get("value", "").strip()
        if label and not re.match(r"^Q\d+$", label):
            out.append((label, year))
    return out


def fetch_wikipedia_fr_text(page_title: str) -> str:
    params = urllib.parse.urlencode({
        "action": "query", "prop": "revisions", "rvprop": "content",
        "rvslots": "main", "format": "json", "redirects": "1", "titles": page_title,
    })
    data = http_get_json(f"{WIKIPEDIA_FR_API_URL}?{params}")
    for page in data.get("query", {}).get("pages", {}).values():
        revs = page.get("revisions", [])
        if revs:
            return revs[0].get("slots", {}).get("main", {}).get("*", "")
    return ""


def run_internal_audit(db: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    for t in db.get("themes", []):
        tid, reps = t.get("id", ""), t.get("reponses", [])
        if not reps:
            issues.append(f"Thème {tid} sans aucune réponse.")
            continue
        if tid in ALLOW_REPEAT_IDS:
            continue
        seen: set[str] = set()
        for r in reps:
            txt = (r.get("text") if isinstance(r, dict) else str(r)).strip()
            key = normalize(base_entity_name(txt))
            if key in seen:
                issues.append(f"Doublon détecté dans {tid} : « {txt} »")
            seen.add(key)
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Double fact-checking Gamiju 90+ (3 éditions)")
    parser.add_argument("--db", default="reponses_gamiju_clean.json")
    parser.add_argument("--report", default="FACTCHECK_REPORT.md")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    db_path = Path(args.db)
    db = json.loads(db_path.read_text(encoding="utf-8"))
    themes = db.get("themes", [])
    today = dt.date.today().isoformat()

    audit_issues = run_internal_audit(db)
    auto_themes = [t for t in themes if t.get("mode_maj") == "auto"]
    fige_count = len(themes) - len(auto_themes)

    verified_updates: list[str] = []
    blocked_conflicts: list[str] = []
    api_warnings: list[str] = []
    json_modified = False

    # Cache Wikidata + Wikipedia calls by (qid, title) so shared rules between 90+ & Away are queried once
    wd_cache: dict[tuple[str, str], list[tuple[str, str]]] = {}
    wiki_cache: dict[str, str] = {}

    for t in auto_themes:
        tid = t["id"]
        rule = DOUBLE_CHECK_RULES.get(tid)
        if not rule or args.offline:
            continue

        existing_norm = {
            normalize(base_entity_name(r["text"]))
            for r in t.get("reponses", [])
            if isinstance(r, dict) and r.get("text")
        }

        wkey = (rule["wikidata_qid"], rule["type"])
        if wkey not in wd_cache:
            try:
                wd_cache[wkey] = query_wikidata_candidates(rule)
            except Exception as exc:
                api_warnings.append(f"{rule['label']} — erreur Wikidata : {exc}")
                wd_cache[wkey] = []
        wtitle = rule["wiki_fr_title"]
        if wtitle not in wiki_cache:
            try:
                wiki_cache[wtitle] = normalize(fetch_wikipedia_fr_text(wtitle))
            except Exception as exc:
                api_warnings.append(f"{rule['label']} — erreur Wikipedia FR : {exc}")
                wiki_cache[wtitle] = ""

        wiki_norm = wiki_cache[wtitle]
        if not wiki_norm:
            continue

        for name, year in wd_cache[wkey]:
            cand_key = normalize(base_entity_name(name))
            if not cand_key or cand_key in existing_norm:
                continue
            if cand_key in wiki_norm and (not year or year in wiki_norm):
                entry_text = f"{name} ({year})" if year and rule["type"] == "team_coaches" else (
                    f"{name} (1)" if rule["type"] == "award_winners" else name
                )
                verified_updates.append(f"{rule['label']} : **+ {entry_text}** — confirmé Wikidata + Wikipedia FR ({year or 'n/a'})")
                if args.apply:
                    t["reponses"].append({"text": entry_text, "group": ""})
                    t["derniere_maj"] = today
                    t["statut_verification"] = "verifie_2_sur_2"
                    existing_norm.add(cand_key)
                    json_modified = True
            else:
                blocked_conflicts.append(f"{rule['label']} : « {name} » ({year}) non confirmé sur Wikipedia FR -> bloqué")

    if json_modified and args.apply:
        db["derniere_maj"] = today
        for gk, ginfo in db.get("games", {}).items():
            gthemes = [t for t in themes if t.get("jeu") == gk]
            ginfo["themes_count"] = len(gthemes)
            ginfo["reponses_count"] = sum(len(t["reponses"]) for t in gthemes)
        db_path.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Rapport de Double Fact-Checking — Gamiju Triplé 90+ ({today})",
        "",
        f"- **Thèmes analysés :** {len(themes)} ({len(auto_themes)} `auto`, {fige_count} `fige` verrouillés)",
        f"- **Double contrôle automatique actif :** {len(DOUBLE_CHECK_RULES)} thèmes (sur les 3 jeux)",
        f"- **Ajouts vérifiés 2/2 (Wikidata + Wikipedia FR) :** {len(verified_updates)}",
        f"- **Divergences bloquées :** {len(blocked_conflicts)}",
        f"- **Anomalies d'intégrité locale :** {len(audit_issues)}",
        "",
    ]
    if verified_updates:
        lines += ["## Ajouts vérifiés (2/2)", ""] + [f"- {x}" for x in verified_updates] + [""]
    if blocked_conflicts:
        lines += ["## Divergences bloquées", ""] + [f"- {x}" for x in blocked_conflicts] + [""]
    if audit_issues:
        lines += ["## Alertes d'intégrité interne", ""] + [f"- {x}" for x in audit_issues] + [""]
    if api_warnings:
        lines += ["## Avertissements réseau / API", ""] + [f"- {x}" for x in api_warnings] + [""]

    Path(args.report).write_text("\n".join(lines), encoding="utf-8")
    print(f"Audit OK | Thèmes={len(themes)} | Vérifiés 2/2={len(verified_updates)} | Bloqués={len(blocked_conflicts)} | Anomalies={len(audit_issues)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
