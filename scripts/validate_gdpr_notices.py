#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-notices (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_notices.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), informative come
documenti con copertura (integrale, estratto, solo indice), elementi attesi letti da una fonte
esaminata, dichiarati o promemoria neutri PROPOSTA, riscontri per elemento VERIFICATI SOLO contro il
testo integrale dell'informativa fornito ed esaminato (con data del documento completa), lacune per
elemento coerenti con i riscontri, fonti da consultare per CATEGORIA, esito determinato dalle regole,
assenza di giudizi di conformità, di riscritture o testi proposti, di norme, importi e termini a memoria
e di dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti restano per
categoria, senza nominare fonti o autorità italiane. NON giudica la conformità dell'informativa, NON la
riscrive e NON verifica che i documenti esistano o dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-notices"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
INF_CATEGORIE = {"informativa_online", "informativa_cartacea", "informativa_app", "altro"}
RACCOLTA = {"diretta", "indiretta", "entrambe"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "informative",
            "elementi_attesi", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("informative", "elementi_attesi", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = LISTS[:4]
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}

# Giudizi di conformità, riscritture e testi proposti: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("riscrit", "bozza", "testo_propost", "testo_suggerit", "testo_nuov", "formulazion", "chiarezz",
                   "leggibil", "esaustiv", "complet")
EXTRA_ASSERTIVE = [
    r"\b(l')?informativa\s+(è|risulta|appare|sarebbe|resta)\s+(non\s+)?(complet\w+|incomplet\w+|conform\w+|corrett\w+|trasparent\w+|chiar\w+|"
    r"esaustiv\w+|carent\w+|a norma|in regola|idone\w+|sufficient\w+|adegua\w+|valid\w+)",
    r"\b(manca|mancano|omess\w+|assent\w+)\s+(nell'informativa|nel testo)\b.{0,40}\b(obbligator\w+|richiest\w+|dovut\w+)",
    r"\b(testo|formulazione|versione|clausola)\s+(proposta|proposto|suggerita|suggerito|consigliata|riscritta|riscritto|migliorata|corretta|corretto)\b",
    r"\b(ecco|di seguito)\s+(la\s+|il\s+)?(nuov\w+|bozza|testo|informativa)\b",
    r"\b(andrebbe|andrebbero|andava)\s+(aggiunt\w+|inserit\w+|modificat\w+|integrat\w+|riscritt\w+|corrett\w+)",
    r"\b(è|sono|risulta|risultano)\s+(un\s+|una\s+)?(violazione|inadempienz\w+|difformit\w+)\b",
    r"\b(informativa|testo)\s+(non\s+)?(rispetta|rispettano|soddisfa|soddisfano)\b",
]
EXTRA_WORDS = [r"\bincomplet\w+", r"\bscorrett\w+", r"\besaustiv\w+", r"\binadempien\w+", r"\bdifformit\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = repo_skills() if skills is None else set(skills)

    if not vc.check_fact(doc["stato_membro"], "stato_membro", errs, EL_STATUSES):
        return errs
    st_membro = doc["stato_membro"].get("status")

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- elementi attesi (letti da una fonte esaminata, dichiarati o promemoria PROPOSTA) ---
    el_ids = vc.check_elementi_attesi(doc["elementi_attesi"], by_id, errs)

    # --- informative: documenti con copertura, riscontri per elemento, lacune ---
    inf_ids = vc.check_evidenze(doc["informative"], INF_CATEGORIE, errs, name="informativa",
                                extra_keys={"copertura", "tipo_raccolta", "riscontri", "lacune"})
    vc.check_copertura(doc["informative"], errs, "informativa")
    for i, inf in enumerate(doc["informative"], 1):
        if isinstance(inf, dict) and isinstance(inf.get("tipo_raccolta"), dict):
            vc.check_fact(inf["tipo_raccolta"], f"informativa {i}, tipo_raccolta", errs, vc.FACT_STATUSES, enum=RACCOLTA)
        elif isinstance(inf, dict) and "tipo_raccolta" in inf:
            errs.append(f"informativa {i}: tipo_raccolta deve essere un oggetto con value, status e campi di fonte")
    ris_status = vc.check_riscontri(doc["informative"], el_ids, errs, "informativa")
    vc.unique_ids(doc["informative"], "informative", errs)

    # --- domande, rinvii ---
    inf_known = bool([x for x in doc["informative"] if isinstance(x, dict)])
    targets = {"stato_membro": st_membro, "informative": "DICHIARATO" if inf_known else "MANCANTE"}
    for inf in doc["informative"]:
        if isinstance(inf, dict) and isinstance(inf.get("id"), str):
            for e in el_ids:
                targets.setdefault(f"{inf['id']}.{e}", ris_status.get(f"{inf['id']}.{e}", "MANCANTE"))
    for coll in ("informative", "fonti_da_consultare", "elementi_attesi"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_state = st_membro == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "informative"], errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(doc["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"elemento atteso {i}: etichetta", e.get("etichetta")) for i, e in enumerate(doc["elementi_attesi"], 1) if isinstance(e, dict)],
                         errs)

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not inf_known:
        blocked_data = "nessuna informativa dichiarata o fornita: perimetro della scheda ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    infs = [x for x in doc["informative"] if isinstance(x, dict)]
    if any(x.get("status") != "VERIFICATO" for x in infs):
        blockers.append("informative non fornite, non esaminate o senza testo integrale")
    els = [e for e in doc["elementi_attesi"] if isinstance(e, dict)]
    if not els or any(e.get("status") not in ("VERIFICATO", "DICHIARATO") for e in els):
        blockers.append("elementi attesi assenti o non ancora riscontrati con la fonte (promemoria PROPOSTA o da confermare)")
    if any(ris_status.get(f"{x.get('id')}.{e}") not in ("VERIFICATO", "NON_APPLICABILE") for x in infs for e in el_ids):
        blockers.append("riscontri per elemento mancanti, dichiarati, da confermare o in conflitto")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_notices.py", validate))
