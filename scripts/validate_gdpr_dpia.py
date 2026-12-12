#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-dpia (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_dpia.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), trattamento descritto
solo con fatti dichiarati o letti, rischi dichiarati o PROPOSTA con valori null (la valutazione
riportata è solo quella dichiarata da chi la fa, mai della skill), misure solo dichiarate o lette con
riferimenti ai rischi esistenti, consultazioni dichiarate o lette (mai la consultazione dell'autorità
proposta), fonti da consultare per CATEGORIA, esito determinato dalle regole, assenza di conclusioni
sul rischio residuo, sull'obbligatorietà della valutazione d'impatto e di pareri, di norme, importi e
termini a memoria e di dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le
fonti restano per categoria, senza nominare fonti o autorità italiane. NON dice se la valutazione sia
dovuta, NON valuta il rischio e NON verifica che i documenti esistano o dicano quanto riportato.
"""
import copy, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-dpia"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "linee_guida_comitato", "elenchi_autorita", "normativa_nazionale"}
ESSENZIALI_FONTI = ("testo_regolamento",)
RUOLI = {"titolare", "responsabile"}
TRATT_FACTS = ("descrizione", "finalita", "categorie_dati", "categorie_interessati", "mezzi", "portata")
TRATT_ESSENTIAL = ("descrizione", "finalita")
CONS_TIPI = {"dpo", "interessati", "responsabile", "autorita_controllo", "altro"}
EVID_CATEGORIE = {"descrizione_trattamento", "registro_trattamenti", "analisi_rischi", "valutazione_dpo",
                  "documentazione_misure", "bozza_dpia", "altro"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "ruolo", "trattamento",
            "rischi", "misure", "consultazioni", "evidenze", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("rischi", "misure", "consultazioni", "evidenze", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("rischi", "misure", "consultazioni", "evidenze", "fonti_da_consultare", "questions")
RISCHIO_KEYS = {"id", "descrizione", "valutazione_dichiarata"} | vc.META
RISCHIO_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "DA_CONFERMARE", "NON_VERIFICABILE"}
MIS_KEYS = {"id", "descrizione", "rischio_ids"} | vc.META
MIS_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
CONS_KEYS = {"id", "tipo", "descrizione", "data", "esito_dichiarato"} | vc.META
CONS_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}
# Testi in cui compaiono le parole di chi ha fatto la valutazione o espresso il parere: dichiarate, non della skill.
DECLARED_VOICE = {"valutazione_dichiarata", "esito_dichiarato"}

# Conclusioni sul rischio, sull'obbligatorietà, pareri: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("residu", "necessari", "obbligator", "esito_dpia", "accettabil", "rischio_elevato", "elevat",
                   "dpia_dovuta", "consultazione_dovuta", "livello_rischio")
EXTRA_ASSERTIVE = [
    r"\bdpia\s+(è|risulta|sarebbe|appare)\s+(non\s+)?(obbligatori\w*|necessari\w*|richiest\w*|dovut\w*|superflu\w*|inutil\w*)\b",
    r"\b(è|risulta|sarebbe)\s+(non\s+)?(necessari\w+|obbligatori\w+|richiest\w+|dovut\w+)\s+(una\s+|la\s+|svolgere\s+|effettuare\s+)?(dpia|valutazione\s+d'impatto)\b",
    r"\bnon\s+(serve|occorre|è\s+necessario\s+fare)\s+(una\s+|la\s+)?(dpia|valutazione)\b",
    r"\b(serve|occorre|bisogna\s+fare)\s+(una\s+|la\s+)?dpia\b",
    r"\brischio\s+residuo\s+(è|risulta|resta|rimane|appare|sarebbe)\b",
    r"\brischi\w*\s+(è|risulta|resta|rimane|appare|sono|risultano)\s+(basso|bassa|bassi|alto|alta|alti|elevat\w+|accettabil\w+|contenut\w+|mitigat\w+|ridott\w+|azzerat\w+)\b",
    r"\b(il\s+)?trattamento\s+(è|risulta|presenta|comporta)\s+(un\s+)?(rischio\s+)?(elevat\w+|alto|alta)\b",
    r"\bconsultazione\s+preventiva\s+(è\s+|risulta\s+)?(dovuta|obbligatoria|necessaria|non necessaria|non dovuta)\b",
    r"\bparere\s+(favorevole|negativo|positivo)\b",
    r"\b(a|ad)\s+rischio\s+(alto|elevato)\b|\brischio\s+(alto|elevato)\s+per\b",
    r"\bva\s+(fatta|redatta|svolta|eseguita)\s+(la\s+|una\s+)?(dpia|valutazione)\b",
]
EXTRA_WORDS = [r"\baccettabil\w+", r"\befficac\w+", r"\binefficac\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def _strip_declared_voice(node):
    """Copia della scheda senza i campi in cui compaiono le parole dichiarate di chi ha valutato o consultato."""
    n = copy.deepcopy(node)
    for coll in ("rischi", "consultazioni"):
        if isinstance(n.get(coll), list):
            for it in n[coll]:
                if isinstance(it, dict):
                    for k in DECLARED_VOICE:
                        it.pop(k, None)
    return n


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    if not isinstance(doc, dict):
        return ["la scheda deve essere un oggetto JSON"]
    errs = vc.check_forbidden(_strip_declared_voice(doc), EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS)
    for coll in ("rischi", "consultazioni"):
        for i, it in enumerate(doc.get(coll, []) if isinstance(doc.get(coll), list) else [], 1):
            if not isinstance(it, dict):
                continue
            for k in DECLARED_VOICE & set(it):
                v = it[k]
                if isinstance(v, str):
                    for what, rx in vc.PERSONAL_RE:
                        if rx.search(v):
                            errs.append(f"dato personale di una persona fisica ({what}) non ammesso nel testo della scheda: {coll} {i}, {k}")
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = repo_skills() if skills is None else set(skills)

    facts = {}
    if not vc.check_fact(doc["stato_membro"], "stato_membro", errs, vc.FACT_STATUSES | {"NON_APPLICABILE"}):
        return errs
    facts["stato_membro"] = doc["stato_membro"]
    if not vc.check_fact(doc["ruolo"], "ruolo", errs, vc.FACT_STATUSES, enum=RUOLI):
        return errs
    facts["ruolo"] = doc["ruolo"]
    if doc["ruolo"].get("status") == "DA_CONFERMARE" and doc["ruolo"].get("value") is not None:
        errs.append("ruolo: DA_CONFERMARE richiede value null (contitolarità o ruolo incerto: null e rinvio a gdpr-scope-roles)")
    tr = doc["trattamento"]
    if not vc.keys_exact(tr, set(TRATT_FACTS), "trattamento", errs):
        return errs
    for k in TRATT_FACTS:
        if not vc.check_fact(tr[k], f"trattamento, {k}", errs, vc.FACT_STATUSES):
            return errs
        facts[k] = tr[k]
    vc.no_digits(tr["portata"].get("value"), "trattamento, portata: value", errs)
    vc.no_digits(tr["portata"].get("note"), "trattamento, portata: note", errs)

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- rischi: dichiarati o proposti (PROPOSTA a valori null) ---
    for i, r in enumerate(doc["rischi"], 1):
        lab = f"rischio {i}"
        if not vc.keys_exact(r, RISCHIO_KEYS, lab, errs):
            continue
        if vc.is_placeholder(r.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (evento o minaccia descritti in parole, non una valutazione)")
        vc.opt_text(r.get("valutazione_dichiarata"), f"{lab}: valutazione_dichiarata", errs)
        vc.no_digits(r.get("valutazione_dichiarata"), f"{lab}: valutazione_dichiarata", errs)
        st = r.get("status")
        vc.check_meta(r, lab, errs, RISCHIO_STATUSES, True, value_needs_value=False)
        if st == "PROPOSTA":
            if r.get("valutazione_dichiarata") is not None:
                errs.append(f"{lab}: PROPOSTA richiede valutazione_dichiarata null (la skill non valuta: nessun valore)")
            if r.get("note") is None:
                errs.append(f"{lab}: PROPOSTA richiede una nota (voce di lavoro neutra, da riscontrare con il titolare)")
        elif st not in vc.KNOWN and r.get("valutazione_dichiarata") is not None:
            errs.append(f"{lab}: valutazione_dichiarata solo con VERIFICATO o DICHIARATO (come la dichiara o la riporta chi l'ha fatta)")
        if st == "DICHIARATO" and r.get("valutazione_dichiarata") is not None and r.get("note") is None:
            errs.append(f"{lab}: valutazione dichiarata richiede una nota che dica da chi proviene")
    rischio_ids = vc.unique_ids(doc["rischi"], "rischi", errs)

    # --- misure dichiarate ---
    for i, m in enumerate(doc["misure"], 1):
        lab = f"misura {i}"
        if not vc.keys_exact(m, MIS_KEYS, lab, errs):
            continue
        if vc.is_placeholder(m.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (misura dichiarata o letta)")
        vc.check_meta(m, lab, errs, MIS_STATUSES, True, value_needs_value=False)
        ids = m.get("rischio_ids")
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
            errs.append(f"{lab}: rischio_ids deve essere un elenco di id di rischi (anche vuoto)")
        else:
            for x in ids:
                if x not in rischio_ids:
                    errs.append(f"{lab}: rischio_ids '{x}' non è l'id di un rischio")
    vc.unique_ids(doc["misure"], "misure", errs)

    # --- consultazioni ---
    for i, c in enumerate(doc["consultazioni"], 1):
        lab = f"consultazione {i}"
        if not vc.keys_exact(c, CONS_KEYS, lab, errs):
            continue
        if c.get("tipo") not in CONS_TIPI:
            errs.append(f"{lab}: tipo '{c.get('tipo')}' non ammesso (ammessi: {', '.join(sorted(CONS_TIPI))})")
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (con chi, su che cosa; senza dati personali)")
        vc.opt_date(c.get("data"), f"{lab}: data", errs, partial=True)
        vc.opt_text(c.get("esito_dichiarato"), f"{lab}: esito_dichiarato", errs)
        st = c.get("status")
        vc.check_meta(c, lab, errs, CONS_STATUSES, True, value_needs_value=False)
        if st not in vc.KNOWN and (c.get("data") is not None or c.get("esito_dichiarato") is not None):
            errs.append(f"{lab}: data ed esito_dichiarato solo con VERIFICATO o DICHIARATO")
        if st == "PROPOSTA":
            if c.get("tipo") == "autorita_controllo":
                errs.append(f"{lab}: la consultazione dell'autorità non è proposta dalla skill (solo dichiarata o letta): PROPOSTA ammessa per dpo, interessati, responsabile, altro")
            if c.get("note") is None:
                errs.append(f"{lab}: PROPOSTA richiede una nota (promemoria neutro da riscontrare con il titolare)")
        if c.get("esito_dichiarato") is not None and st == "DICHIARATO" and c.get("note") is None:
            errs.append(f"{lab}: esito dichiarato richiede una nota che dica da chi proviene")
    vc.unique_ids(doc["consultazioni"], "consultazioni", errs)

    vc.check_evidenze(doc["evidenze"], EVID_CATEGORIE, errs)

    # --- domande, rinvii ---
    st = {k: facts[k].get("status") for k in facts}
    targets = dict(st)
    for coll in ("rischi", "misure", "consultazioni", "evidenze", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_state = st["stato_membro"] == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro"] + list(TRATT_ESSENTIAL), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)
    if st["ruolo"] == "DA_CONFERMARE" and not any(isinstance(r, dict) and r.get("skill") == "gdpr-scope-roles" for r in doc["rinvii"]):
        errs.append("rinvii: ruolo DA_CONFERMARE (contitolarità o ruolo incerto): serve il rinvio testuale a gdpr-scope-roles")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale e quali elenchi dell'autorità consultare"
    elif st["descrizione"] in unknown:
        blocked_data = "trattamento non descritto: oggetto della valutazione ignoto"
    stuck_what = [k for k in ("stato_membro", "descrizione") if st[k] in stuck] + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    L = lambda k: [x for x in doc[k] if isinstance(x, dict)]
    blockers = []
    if st["ruolo"] not in vc.KNOWN or st["stato_membro"] not in vc.KNOWN:
        blockers.append("Stato membro o ruolo non noti")
    if any(st[k] not in vc.KNOWN for k in TRATT_FACTS):
        blockers.append("descrizione del trattamento incompleta (elementi mancanti, da confermare o in conflitto)")
    rs = L("rischi")
    if not any(r.get("status") in vc.KNOWN for r in rs) or any(r.get("status") in ("DA_CONFERMARE", "NON_VERIFICABILE") for r in rs):
        blockers.append("rischi dichiarati assenti o da confermare")
    ms = L("misure")
    if not any(m.get("status") in vc.KNOWN for m in ms) or any(m.get("status") not in vc.KNOWN for m in ms):
        blockers.append("misure dichiarate assenti o da confermare")
    cs = L("consultazioni")
    if not cs or any(c.get("status") not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") for c in cs):
        blockers.append("consultazioni assenti, proposte o ancora aperte")
    ev = L("evidenze")
    if not any(e.get("status") == "VERIFICATO" for e in ev) or any(e.get("status") not in ("VERIFICATO", "PROPOSTA", "NON_APPLICABILE") for e in ev):
        blockers.append("evidenze assenti, non fornite o mancanti")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_dpia.py", validate))
