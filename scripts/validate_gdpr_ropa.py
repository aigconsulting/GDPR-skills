#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-ropa (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_ropa.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), voci del registro con
finalità, categorie, destinatari, trasferimenti, conservazione (periodo in campi numerici, mai nel testo)
e misure solo dichiarate o lette (nessun valore inventato), lacune per voce coerenti con gli stati,
fonti da consultare per CATEGORIA, esito determinato dalle regole, assenza di conclusioni sulla
completezza o sulla conformità del registro, di basi giuridiche, esenzioni, norme, importi e termini a
memoria e di dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti
restano per categoria, senza nominare fonti o autorità italiane. NON valuta se il registro sia dovuto o
completo e NON verifica che i documenti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-ropa"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "indicazioni_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
RUOLI = {"titolare", "responsabile"}
UNITA = {"giorni", "mesi", "anni"}
TEXT_ELEMENTS = ("finalita", "categorie_interessati", "categorie_dati", "destinatari", "misure")
ELEMENTS = ("finalita", "categorie_interessati", "categorie_dati", "destinatari", "trasferimenti", "conservazione", "misure")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "ruolo",
            "trattamenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("trattamenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("trattamenti", "fonti_da_consultare", "questions")
TRATT_KEYS = {"id", "nome"} | set(ELEMENTS) | {"lacune"}
TRASF_KEYS = {"presenti", "descrizione"} | vc.META
CONS_KEYS = {"periodo_valore", "periodo_unita", "criterio"} | vc.META
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

# Conclusioni sul registro, basi giuridiche, esenzioni: mai prodotte dalla skill.
EXTRA_KEY_PARTS = ("complet", "esaustiv", "esenzion", "esonero", "liceit")
EXTRA_EXACT = {"base_giuridica", "lawful_basis", "basi_giuridiche"}
EXTRA_ASSERTIVE = [
    r"\b(il\s+)?registro\s+(è|risulta|appare|sarebbe)\s+(non\s+)?(completo|incompleto|conforme|aggiornato|corretto|esaustivo|dovuto)\b",
    r"\b(è|risulta|sarebbe)\s+(lecit\w+|illecit\w+|legittim\w+)\b",
    r"\b(non\s+)?(siete|è|sono|sei)\s+(tenut\w+|obbligat\w+)\s+(a|di)\s+(tenere|redigere|istituire)\b",
    r"\b(esente|esenti|esonerat\w+|esclus\w+)\s+(dall'obbligo|dal registro|dalla tenuta)\b",
    r"\brientr\w+\s+(nell'|nella|nelle)\s*(esenzion\w+|deroga)\b",
    r"\bobbligo\s+(di\s+)?(tenere|redigere|istituire)\s+(il\s+)?registro\b",
]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def _text_el(o, lab, errs):
    vc.check_fact(o, lab, errs, EL_STATUSES)


def _trasferimenti(o, lab, errs):
    if not vc.keys_exact(o, TRASF_KEYS, lab, errs):
        return None
    pr, de = o.get("presenti"), o.get("descrizione")
    if pr is not None and not isinstance(pr, bool):
        errs.append(f"{lab}: presenti deve essere true, false o null (come dichiarato)")
    vc.opt_text(de, f"{lab}: descrizione", errs)
    st = o.get("status")
    full = isinstance(pr, bool) and (pr is False or de is not None)
    vc.check_meta(o, lab, errs, EL_STATUSES, full)
    if pr is False and de is not None:
        errs.append(f"{lab}: descrizione richiede presenti true (nessun trasferimento dichiarato: descrizione null)")
    if pr is None and de is not None:
        errs.append(f"{lab}: descrizione senza presenti: dichiarare prima se ci sono trasferimenti")
    if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE") and (pr is not None or de is not None):
        errs.append(f"{lab}: {st} richiede presenti e descrizione null")
    if st == "DA_CONFERMARE" and pr is True and de is not None:
        errs.append(f"{lab}: DA_CONFERMARE con presenti true richiede descrizione null (destinazione non indicata)")
    return st


def _conservazione(o, lab, errs):
    if not vc.keys_exact(o, CONS_KEYS, lab, errs):
        return None
    v, u, cr = o.get("periodo_valore"), o.get("periodo_unita"), o.get("criterio")
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
        errs.append(f"{lab}: periodo_valore deve essere un intero positivo o null (mai 0 inventato)")
    if u is not None and u not in UNITA:
        errs.append(f"{lab}: periodo_unita '{u}' non ammessa (ammesse: {', '.join(sorted(UNITA))} oppure null)")
    if (v is None) != (u is None):
        errs.append(f"{lab}: periodo_valore e periodo_unita vanno insieme (entrambi valorizzati o entrambi null)")
    vc.opt_text(cr, f"{lab}: criterio", errs)
    vc.no_digits(cr, f"{lab}: criterio", errs)
    vc.no_digits(o.get("note"), f"{lab}: note", errs)
    st = o.get("status")
    has = (v is not None and u is not None) or cr is not None
    vc.check_meta(o, lab, errs, EL_STATUSES, has)
    if st in ("NON_APPLICABILE",) and (v is not None or u is not None or cr is not None):
        errs.append(f"{lab}: NON_APPLICABILE richiede periodo e criterio null")
    if st in ("DA_CONFERMARE",) and (v is not None or u is not None):
        errs.append(f"{lab}: DA_CONFERMARE richiede periodo null (il periodo non si assegna per inferenza)")
    return st


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, (), EXTRA_EXACT)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = repo_skills() if skills is None else set(skills)

    facts = {}
    facts["stato_membro"] = doc["stato_membro"]
    if not vc.check_fact(doc["stato_membro"], "stato_membro", errs, EL_STATUSES):
        return errs
    facts["ruolo"] = doc["ruolo"]
    if not vc.check_fact(doc["ruolo"], "ruolo", errs, vc.FACT_STATUSES, enum=RUOLI):
        return errs
    if doc["ruolo"].get("status") == "DA_CONFERMARE" and doc["ruolo"].get("value") is not None:
        errs.append("ruolo: DA_CONFERMARE richiede value null (contitolarità o ruolo incerto: null e rinvio a gdpr-scope-roles)")

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- voci del registro ---
    el_status = {}  # "<id>.<elemento>" -> stato
    closed_all = True
    for i, t in enumerate(doc["trattamenti"], 1):
        lab = f"trattamento {i}"
        if not vc.keys_exact(t, TRATT_KEYS, lab, errs):
            closed_all = False
            continue
        if vc.is_placeholder(t.get("nome")):
            errs.append(f"{lab}: nome reale richiesto (attività di trattamento con le parole dell'utente)")
        st_map = {}
        for el in TEXT_ELEMENTS:
            _text_el(t[el], f"{lab}, {el}", errs)
            if isinstance(t[el], dict):
                st_map[el] = t[el].get("status")
        st_map["trasferimenti"] = _trasferimenti(t["trasferimenti"], f"{lab}, trasferimenti", errs) if isinstance(t["trasferimenti"], dict) else None
        st_map["conservazione"] = _conservazione(t["conservazione"], f"{lab}, conservazione", errs) if isinstance(t["conservazione"], dict) else None
        if isinstance(t.get("id"), str):
            for el, s in st_map.items():
                el_status[f"{t['id']}.{el}"] = s
        # lacune per voce: coerenti con gli stati
        lac = t.get("lacune")
        expected = {el for el, s in st_map.items() if s in OPEN_EL}
        if not isinstance(lac, list) or any(not isinstance(x, str) for x in lac):
            errs.append(f"{lab}: lacune deve essere un elenco di nomi di elementi")
        else:
            bad = [x for x in lac if x not in ELEMENTS]
            if bad:
                errs.append(f"{lab}: lacune contiene nomi non ammessi ({', '.join(map(str, bad))}; ammessi: {', '.join(ELEMENTS)})")
            if len(set(lac)) != len(lac):
                errs.append(f"{lab}: lacune contiene voci duplicate")
            if set(lac) - set(bad) != expected:
                errs.append(f"{lab}: lacune non coerenti con gli stati: devono elencare esattamente gli elementi MANCANTE, DA_CONFERMARE, "
                            f"NON_VERIFICABILE o CONFLITTO_FONTI (attese: {', '.join(sorted(expected)) or 'nessuna'})")
        if expected:
            closed_all = False
    vc.unique_ids(doc["trattamenti"], "trattamenti", errs)

    # --- domande, rinvii ---
    st = {k: facts[k].get("status") for k in facts}
    trat_known = bool([t for t in doc["trattamenti"] if isinstance(t, dict)])
    targets = {"stato_membro": st["stato_membro"], "ruolo": st["ruolo"], "trattamenti": "DICHIARATO" if trat_known else "MANCANTE"}
    for k, s in el_status.items():
        targets.setdefault(k, s)
    for it in doc["fonti_da_consultare"]:
        if isinstance(it, dict) and isinstance(it.get("id"), str):
            targets.setdefault(it["id"], it.get("status"))
    na_state = st["stato_membro"] == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "ruolo", "trattamenti"], errs, doc=doc)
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
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not trat_known:
        blocked_data = "nessuna attività di trattamento dichiarata: perimetro del registro ignoto"
    stuck_what = [k for k in ("stato_membro", "ruolo") if st[k] in stuck] + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if any(st[k] not in vc.KNOWN for k in st):
        blockers.append("Stato membro o ruolo non noti")
    if not closed_all:
        blockers.append("lacune nelle voci del registro (elementi mancanti, da confermare o in conflitto)")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_ropa.py", validate))
