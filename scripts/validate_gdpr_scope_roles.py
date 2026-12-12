#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-scope-roles (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_scope_roles.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), fatti sull'ambito
(Stato membro mai dedotto dalla sede, dati personali, stabilimento, interessati nell'Unione) solo
dichiarati o letti, attori con ruolo SOLO dichiarato o letto in un documento (mai assegnato dalla
skill) e con i fatti su finalità e mezzi riportati a parte, rapporti e accordi come documenti (non
forniti: DICHIARATO), fonti da consultare per CATEGORIA, esito determinato dalle regole, assenza di
qualificazioni conclusive di ruolo e di ambito, di pareri, norme, importi e termini a memoria e di dati
personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti restano per categoria,
senza nominare fonti o autorità italiane. NON qualifica il ruolo, NON conclude sull'ambito del
regolamento e NON verifica che i documenti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-scope-roles"
ORCHESTRATOR = "gdpr-orchestrator"
NIS2_SCOPE = "cybersecurity-skills/nis2-scope-classifier"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "linee_guida_comitato", "normativa_nazionale", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
RUOLI = {"titolare", "contitolare", "responsabile", "sub_responsabile"}
RAPPORTI_CATEGORIE = {"contratto_servizio", "accordo_nomina", "accordo_contitolarita", "istruzioni_scritte", "altro"}
FATTI = ("stato_membro", "soggetto", "trattamento", "dati_personali", "stabilimento_ue", "interessati_ue")
BOOL_FATTI = ("dati_personali", "stabilimento_ue", "interessati_ue")
ESSENZIALI = ("stato_membro", "soggetto", "trattamento")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | \
           {"attori", "rapporti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("attori", "rapporti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("attori", "rapporti", "fonti_da_consultare", "questions")
ATTORE_KEYS = {"id", "attore", "etichetta_contrattuale", "decide_finalita", "decide_mezzi", "ruolo_dichiarato"} | vc.META
RAPPORTO_KEYS = {"attori_ids"}

# Qualificazioni di ruolo e di ambito: mai prodotte dalla skill.
EXTRA_KEY_PARTS = ("qualific", "applicabil", "in_ambito", "fuori_ambito", "rientra", "ruolo_effettivo", "ruolo_corretto",
                   "ruolo_concluso", "esito_ambito", "esclus")
ROLE_NOUN = r"(contitolar\w+|titolar\w+|(?:sub-?)?responsabil\w+\s+(?:del|dei|dello)\s+(?:trattament\w+|dati))"
EXTRA_ASSERTIVE = [
    rf"\b(è|siete|sei|sono|risulta|risultano|sarebbe|sarebbero|agisce|agiscono|opera|operano)\s+(come\s+|in qualità di\s+)?(il\s+|la\s+|un\s+|una\s+|i\s+|le\s+)?{ROLE_NOUN}",
    r"\b(si qualifica|va qualificat\w+|qualifichiamo|è qualificabile|si configura|configura)\s+(come|in)\b",
    r"\b(il\s+)?(regolamento|gdpr)\s+(si applica|non si applica|trova applicazione|è applicabile|non è applicabile)\b",
    r"\b(rientr\w+|ricad\w+)\s+(nell'|nel|nella)\s*(ambito|campo)\b",
    r"\b(fuori|esclus\w+|esent\w+)\s+(dall'|dal|da|dalla)\s*(ambito|campo|regolamento|gdpr)\b",
    r"\b(siete|è|sono|sei|risulta)\s+(non\s+)?soggett\w+\s+(al|alla)\s+(regolamento|gdpr)\b",
    r"\bambito\s+(territoriale|materiale)\s+(è\s+|risulta\s+)?(applicabile|soddisfatto|escluso|integrato)\b",
    r"\bnon\s+(siete|è|sei)\s+(un\s+)?(titolar\w+|responsabil\w+)\b",
]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    # In `riportato` (che cosa dice ciascuna fonte in conflitto) la qualifica di ruolo del documento si cita: è attribuita alla fonte.
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, source_attributed=(EXTRA_ASSERTIVE[0],))
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = (repo_skills() if skills is None else set(skills)) | {NIS2_SCOPE}

    facts = {}
    for k in FATTI:
        facts[k] = doc[k]
        if not vc.check_fact(doc[k], k, errs, vc.FACT_STATUSES, boolean=k in BOOL_FATTI):
            return errs

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- attori: ruolo solo dichiarato o letto ---
    for i, a in enumerate(doc["attori"], 1):
        lab = f"attore {i}"
        if not vc.keys_exact(a, ATTORE_KEYS, lab, errs):
            continue
        if vc.is_placeholder(a.get("attore")):
            errs.append(f"{lab}: attore reale richiesto (soggetto o funzione; ruoli e nomi di azienda, non persone fisiche)")
        vc.opt_text(a.get("etichetta_contrattuale"), f"{lab}: etichetta_contrattuale", errs)
        for k in ("decide_finalita", "decide_mezzi"):
            if a.get(k) is not None and not isinstance(a.get(k), bool):
                errs.append(f"{lab}: {k} deve essere true, false o null (come dichiarato)")
        rv = a.get("ruolo_dichiarato")
        if rv is not None and rv not in RUOLI:
            errs.append(f"{lab}: ruolo_dichiarato '{rv}' non ammesso (ammessi: {', '.join(sorted(RUOLI))} oppure null)")
        vc.check_meta(a, lab, errs, vc.FACT_STATUSES, rv is not None)
        st = a.get("status")
        if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") and any(
                a.get(k) is not None for k in ("etichetta_contrattuale", "decide_finalita", "decide_mezzi")):
            errs.append(f"{lab}: {st} richiede etichetta e fatti su finalità e mezzi null")
        # divergenza meccanica fra ruolo dichiarato e fatti dichiarati: non si registra come ruolo noto
        if st in vc.KNOWN:
            if rv in ("responsabile", "sub_responsabile") and a.get("decide_finalita") is True:
                errs.append(f"{lab}: il ruolo dichiarato ({rv}) diverge dal fatto dichiarato che l'attore decide le finalità: "
                            "DA_CONFERMARE con ruolo_dichiarato null e nota con le due versioni (la skill non sceglie)")
            if rv == "titolare" and a.get("decide_finalita") is False:
                errs.append(f"{lab}: il ruolo dichiarato (titolare) diverge dal fatto dichiarato che l'attore non decide le finalità: "
                            "DA_CONFERMARE con ruolo_dichiarato null e nota con le due versioni (la skill non sceglie)")
    attori_ids = vc.unique_ids(doc["attori"], "attori", errs)

    # --- rapporti e accordi: documenti ---
    vc.check_evidenze(doc["rapporti"], RAPPORTI_CATEGORIE, errs, name="rapporto", extra_keys=RAPPORTO_KEYS)
    for i, r in enumerate(doc["rapporti"], 1):
        if not isinstance(r, dict):
            continue
        ids = r.get("attori_ids")
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids) or len(set(ids)) < 2:
            errs.append(f"rapporto {i}: attori_ids deve elencare almeno due id di attori distinti")
        else:
            for x in ids:
                if x not in attori_ids:
                    errs.append(f"rapporto {i}: attori_ids '{x}' non è l'id di un attore")

    # --- domande, rinvii ---
    st = {k: facts[k].get("status") for k in facts}
    targets = dict(st)
    for coll in ("attori", "rapporti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    dp = facts["dati_personali"]
    na_data = st["dati_personali"] in vc.KNOWN and dp.get("value") is False
    vc.check_questions(doc["questions"], targets, [] if na_data else list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "dati personali dichiarati non trattati: la skill non si applica (nessun dato personale dichiarato)" if na_data else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif st["soggetto"] in unknown:
        blocked_data = "soggetto della scheda non noto o da confermare (una scheda per un solo soggetto)"
    elif st["trattamento"] in unknown:
        blocked_data = "trattamento non descritto: finalità e mezzi ignoti"
    stuck_what = [k for k in ESSENZIALI if st[k] in stuck] + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    L = lambda k: [x for x in doc[k] if isinstance(x, dict)]
    blockers = []
    if any(st[k] not in vc.KNOWN for k in FATTI):
        blockers.append("Stato membro, soggetto, trattamento o fatti sull'ambito non noti")
    at = L("attori")
    if not any(a.get("status") in vc.KNOWN for a in at) or any(a.get("status") not in vc.KNOWN for a in at):
        blockers.append("attori assenti o con ruolo da confermare, mancante o in conflitto")
    rp = L("rapporti")
    if (len(at) >= 2 and not rp) or any(r.get("status") not in ("VERIFICATO", "NON_APPLICABILE") for r in rp):
        blockers.append("rapporti o accordi assenti, non forniti o non esaminati")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_scope_roles.py", validate))
