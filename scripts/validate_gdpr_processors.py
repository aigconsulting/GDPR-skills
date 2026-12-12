#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-processors (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_processors.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), elenco dei fornitori
e dei sub-responsabili con ruolo SOLO dichiarato (mai assegnato dalla skill), atti di designazione e
contratti come documenti con copertura (integrale, estratto, solo indice), elementi contrattuali attesi
letti da una fonte esaminata, dichiarati o promemoria neutri PROPOSTA, riscontri per elemento con stato
secondo la copertura del documento, lacune coerenti con i riscontri, trasferimenti solo come rinvio
testuale a gdpr-international-transfers, fonti da consultare per CATEGORIA, esito determinato dalle
regole, assenza di giudizi di adeguatezza, qualificazioni, scelta del fornitore, firme o accettazioni, di
norme, importi e termini a memoria e di dati personali di persone fisiche. Con Stato membro non
dichiarato come Italia le fonti restano per categoria, senza nominare fonti o autorità italiane. NON
giudica l'adeguatezza del fornitore o dell'accordo, NON sceglie il fornitore e NON verifica che i
documenti esistano o dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-processors"
ORCHESTRATOR = "gdpr-orchestrator"
TRANSFERS = "gdpr-international-transfers"
SCOPE_ROLES = "gdpr-scope-roles"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
ATTO_CATEGORIE = {"contratto_servizio", "accordo_nomina", "istruzioni_scritte", "allegato_misure", "elenco_sub_responsabili", "altro"}
RUOLI = {"responsabile", "sub_responsabile", "altro_dichiarato"}
DESIGNATI = {"responsabile", "sub_responsabile"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "soggetti", "atti",
            "elementi_attesi", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("soggetti", "atti", "elementi_attesi", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = LISTS[:5]
SOGGETTO_KEYS = {"id", "nome", "servizio", "ruolo_dichiarato", "a_monte_id", "trasferimenti_extra_ue"}
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}

# Adeguatezza, qualificazione, scelta del fornitore, firme: mai prodotte dalla skill.
EXTRA_KEY_PARTS = ("qualific", "affidabil", "idone", "scelt", "selezion", "valutazione_fornitore", "rating", "firma",
                   "sottoscri", "accettazion", "ruolo_effettivo", "ruolo_corretto", "fornitore_consigliato", "esclus")
ROLE_NOUN = r"(contitolar\w+|titolar\w+|(?:sub-?)?responsabil\w+)"
EXTRA_ASSERTIVE = [
    r"\b(il\s+|la\s+|lo\s+)?(fornitore|responsabile|sub-?responsabile|società|azienda)\s+(è|risulta|appare|sarebbe|resta)\s+(non\s+)?"
    r"(affidabil\w+|idone\w+|adegua\w+|conform\w+|sicur\w+|in regola|a norma|qualificat\w+|sufficient\w+|sceglibil\w+)",
    r"\b(il\s+|l')?(contratto|accordo|atto|nomina|designazione)\s+(è|risulta|appare|sarebbe|resta)\s+(non\s+)?"
    r"(conform\w+|complet\w+|incomplet\w+|valid\w+|invalid\w+|a norma|in regola|adegua\w+|sufficient\w+|idone\w+|corrett\w+|efficace|efficaci)",
    rf"\b(è|siete|sei|sono|risulta|risultano|sarebbe|agisce|agiscono|opera|operano)\s+(come\s+|in qualità di\s+)?(il\s+|la\s+|un\s+|una\s+|i\s+|le\s+)?{ROLE_NOUN}\s+(del|dei|dello)\b",
    r"\b(si qualifica|va qualificat\w+|qualifichiamo|si configura|configura)\s+(come|in)\b",
    r"\b(scegliete|selezionate|preferite|assumete|incaricate|nominate)\s+(il\s+|la\s+|l')?(fornitore|responsabile|società)\b",
    r"\b(firmat\w+|sottoscritt\w+|accettat\w+)\s+(per conto|a nome)\b|\b(firmo|firmiamo|accetto|accettiamo|sottoscrivo|sottoscriviamo)\s+(per conto|a nome)\b",
    r"\btrasferiment\w+\s+(è|sono|risulta|risultano)\s+(lecit\w+|legittim\w+|adegua\w+|sicur\w+|valid\w+|permess\w+|ammess\w+|consentit\w+)",
    r"\bPaes\w+\s+(è\s+|risulta\s+)?(adeguat\w+|sicur\w+|non\s+adeguat\w+)",
    r"\b(garantisce|garantiscono|garantito|garantiti)\s+(la\s+|il\s+|le\s+|i\s+)?(conformità|sicurezza|riservatezza|protezione)",
]
EXTRA_WORDS = [r"\baffidabil\w+", r"\bcorrett\w+", r"\binadempien\w+", r"\bvalid[aeio]\b", r"\binvalid\w+", r"\bincomplet\w+"]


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
    el_ids = vc.check_elementi_attesi(doc["elementi_attesi"], by_id, errs, name="elemento contrattuale atteso")

    # --- fornitori e sub-responsabili: ruolo solo dichiarato ---
    sog_status = {}
    for i, sg in enumerate(doc["soggetti"], 1):
        lab = f"soggetto {i}"
        if not vc.keys_exact(sg, SOGGETTO_KEYS, lab, errs):
            continue
        if vc.is_placeholder(sg.get("nome")):
            errs.append(f"{lab}: nome reale richiesto (azienda o funzione, non persone fisiche)")
        vc.opt_text(sg.get("servizio"), f"{lab}: servizio", errs)
        if vc.check_fact(sg["ruolo_dichiarato"], f"{lab}, ruolo_dichiarato", errs, vc.FACT_STATUSES, enum=RUOLI) and isinstance(sg.get("id"), str):
            sog_status[f"{sg['id']}.ruolo_dichiarato"] = sg["ruolo_dichiarato"].get("status")
        if vc.check_fact(sg["trasferimenti_extra_ue"], f"{lab}, trasferimenti_extra_ue", errs, vc.FACT_STATUSES, boolean=True) and isinstance(sg.get("id"), str):
            sog_status[f"{sg['id']}.trasferimenti_extra_ue"] = sg["trasferimenti_extra_ue"].get("status")
    sog_ids = vc.unique_ids(doc["soggetti"], "soggetti", errs)
    for i, sg in enumerate(doc["soggetti"], 1):
        if not isinstance(sg, dict) or not isinstance(sg.get("ruolo_dichiarato"), dict):
            continue
        lab, am = f"soggetto {i}", sg.get("a_monte_id")
        if am is not None:
            if not isinstance(am, str) or am not in sog_ids:
                errs.append(f"{lab}: a_monte_id '{am}' non è l'id di un soggetto")
            elif am == sg.get("id"):
                errs.append(f"{lab}: a_monte_id non può essere il soggetto stesso")
            if sg["ruolo_dichiarato"].get("value") == "responsabile":
                errs.append(f"{lab}: a_monte_id solo per un soggetto dichiarato sub-responsabile (per un responsabile dichiarato è null)")

    # --- atti di designazione e contratti: documenti con copertura, riscontri per elemento, lacune ---
    atto_ids = vc.check_evidenze(doc["atti"], ATTO_CATEGORIE, errs, name="atto",
                                 extra_keys={"copertura", "soggetto_id", "riscontri", "lacune"})
    vc.check_copertura(doc["atti"], errs, "atto", estratto_verificato=True)
    for i, a in enumerate(doc["atti"], 1):
        if isinstance(a, dict) and "soggetto_id" in a and (not isinstance(a["soggetto_id"], str) or a["soggetto_id"] not in sog_ids):
            errs.append(f"atto {i}: soggetto_id '{a.get('soggetto_id')}' non è l'id di un soggetto")
    ris_status = vc.check_riscontri(doc["atti"], el_ids, errs, "atto", estratto_presente_verificato=True)
    vc.unique_ids(doc["atti"], "atti", errs)

    # --- domande, rinvii ---
    sog_known = bool([x for x in doc["soggetti"] if isinstance(x, dict)])
    targets = {"stato_membro": st_membro, "soggetti": "DICHIARATO" if sog_known else "MANCANTE"}
    targets.update(sog_status)
    for a in doc["atti"]:
        if isinstance(a, dict) and isinstance(a.get("id"), str):
            for e in el_ids:
                targets.setdefault(f"{a['id']}.{e}", ris_status.get(f"{a['id']}.{e}", "MANCANTE"))
    for coll in ("atti", "fonti_da_consultare", "elementi_attesi"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_state = st_membro == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "soggetti"], errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(doc["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"elemento atteso {i}: etichetta", e.get("etichetta")) for i, e in enumerate(doc["elementi_attesi"], 1) if isinstance(e, dict)],
                         errs)
    rinvii = {r.get("skill") for r in doc["rinvii"] if isinstance(r, dict)}
    sgs = [x for x in doc["soggetti"] if isinstance(x, dict) and isinstance(x.get("ruolo_dichiarato"), dict) and isinstance(x.get("trasferimenti_extra_ue"), dict)]
    if not na_state and any(x["trasferimenti_extra_ue"].get("status") in vc.KNOWN and x["trasferimenti_extra_ue"].get("value") is True for x in sgs) \
            and TRANSFERS not in rinvii:
        errs.append(f"rinvii: trasferimenti dichiarati verso Paesi terzi: serve il rinvio testuale a {TRANSFERS} (la scheda non valuta strumenti né adeguatezza)")
    if not na_state and any(x["ruolo_dichiarato"].get("value") == "altro_dichiarato" for x in sgs) and SCOPE_ROLES not in rinvii:
        errs.append(f"rinvii: ruolo dichiarato diverso da responsabile o sub-responsabile: serve il rinvio testuale a {SCOPE_ROLES}")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not sog_known:
        blocked_data = "nessun fornitore dichiarato: perimetro della scheda ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if any(x["ruolo_dichiarato"].get("status") not in vc.KNOWN or x["trasferimenti_extra_ue"].get("status") not in vc.KNOWN for x in sgs):
        blockers.append("ruolo o trasferimenti di un fornitore non noti, da confermare o in conflitto")
    atti = [a for a in doc["atti"] if isinstance(a, dict)]
    for x in sgs:
        if x["ruolo_dichiarato"].get("value") in DESIGNATI and not any(a.get("soggetto_id") == x.get("id") and a.get("status") == "VERIFICATO" for a in atti):
            blockers.append("fornitore designato senza un atto fornito ed esaminato")
            break
    if any(a.get("status") != "VERIFICATO" for a in atti):
        blockers.append("atti non forniti, non esaminati o senza copertura sufficiente")
    els = [e for e in doc["elementi_attesi"] if isinstance(e, dict)]
    if atti and (not els or any(e.get("status") not in ("VERIFICATO", "DICHIARATO") for e in els)):
        blockers.append("elementi contrattuali attesi assenti o non ancora riscontrati con la fonte (promemoria PROPOSTA o da confermare)")
    if any(ris_status.get(f"{a.get('id')}.{e}") not in ("VERIFICATO", "NON_APPLICABILE") for a in atti for e in el_ids):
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
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_processors.py", validate))
