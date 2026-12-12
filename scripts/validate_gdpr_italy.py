#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-italy (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_italy.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), Stato membro Italia
SOLO se dichiarato (con un altro Stato dichiarato o fuori dall'Unione la skill non si applica), ambiti di
lavoro (etichette: pubblica amministrazione, sanità, lavoro, minori, altro dichiarato) con il fatto
dichiarato dall'utente e le fonti nazionali collegate per id esistente, fonti da consultare per
CATEGORIA (atto nazionale, atti settoriali, provvedimenti dell'autorità), lacune per ambito coerenti con
gli stati e con le fonti esaminate, rinvio testuale a gdpr-garante-proceedings se l'utente dichiara un
procedimento in corso, esito determinato dalle regole, assenza di contenuti normativi italiani citati a
memoria (che cosa prevede la legge o il Garante, età, soglie, termini, articoli), di giudizi di
conformità e di pareri e di dati personali di persone fisiche. NON valuta la disciplina italiana e NON
verifica che le fonti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-italy"
ORCHESTRATOR = "gdpr-orchestrator"
PROCEEDINGS = "gdpr-garante-proceedings"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "atto_nazionale", "atti_settoriali", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("atto_nazionale", "provvedimenti_autorita")
AMBITI = {"pubblica_amministrazione", "sanita", "lavoro", "minori", "altro_dichiarato"}  # etichette di lavoro
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "procedimento_autorita_dichiarato",
            "ambiti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("ambiti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("ambiti", "fonti_da_consultare", "questions")
AMBITO_KEYS = {"id", "etichetta", "fatto", "fonti_ids", "lacune"}
LACUNE = {"fatto", "fonte_nazionale"}
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

# Contenuto normativo italiano a memoria, giudizi sulla disciplina: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("contenuto_norm", "sintesi_norm", "disciplina_vigente", "cosa_prevede", "requisit", "valid")
_SUBJ = r"(la\s+|le\s+|il\s+|lo\s+|l')?(normativa|disciplina|legge|leggi|legislazione|codice|decreto|garante|autorità|provvediment\w+|linee guida)"
EXTRA_ASSERTIVE = [
    rf"\b{_SUBJ}\s*(italian\w+\s+|nazional\w+\s+|di settore\s+|privacy\s+)?(prevede|prevedono|impone|impongono|richiede|richiedono|vieta|vietano|consente|consentono|"
    r"stabilisce|stabiliscono|prescrive|prescrivono|ammette|ammettono|esige|dispone|dispongono|sancisce|ha stabilito|ha previsto|ha vietato|ha prescritto|impone a)\b",
    r"\b(in italia|nel nostro ordinamento|per la pubblica amministrazione|nella sanità|nel lavoro|per i minori|nel rapporto di lavoro)\s+(è|sono|vige|vigono|serve|occorre|va|vanno)\s+(\w+\s+)?"
    r"(obbligator\w+|vietat\w+|permess\w+|consentit\w+|ammess\w+|necessari\w+|richiest\w+|dovut\w+|lecit\w+|illecit\w+)",
    r"\b\d+\s*anni\b|\b(a partire dai|dai|prima dei|sotto i|oltre i|compiuti i|fino ai)\s+\w+\s+anni\b",
    r"\b(è|sono|risulta|risultano)\s+(non\s+)?(lecit\w+|illecit\w+|legittim\w+|ammess\w+|permess\w+|vietat\w+)\b",
    r"\b(la\s+)?(normativa|disciplina)\s+(non\s+)?(si applica|non si applica|si estende|è applicabile|non è applicabile)\b",
    r"\b(non\s+)?(rientrate|rientra|rientrano)\s+(nell'|nella|nelle|fra|tra)\b",
]
EXTRA_WORDS = [r"\blecit\w+", r"\billecit\w+", r"\bapplicabil\w+"]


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
    if not vc.check_fact(doc["procedimento_autorita_dichiarato"], "procedimento_autorita_dichiarato", errs, EL_STATUSES, boolean=True):
        return errs
    sm = doc["stato_membro"]
    st_membro, v_membro = sm.get("status"), sm.get("value")
    st_proc = doc["procedimento_autorita_dichiarato"].get("status")
    other_state = st_membro in vc.KNOWN and isinstance(v_membro, str) and not v_membro.strip().casefold().startswith("ital")
    na_state = st_membro == "NON_APPLICABILE" or other_state

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])
    fonti_ids = {f["id"] for f in doc["fonti_da_consultare"] if isinstance(f, dict) and isinstance(f.get("id"), str)}

    # --- ambiti di lavoro ---
    el_status, closed_all, any_open = {}, True, False
    for i, a in enumerate(doc["ambiti"], 1):
        lab = f"ambito {i}"
        if not vc.keys_exact(a, AMBITO_KEYS, lab, errs):
            closed_all = False
            continue
        if a.get("etichetta") not in AMBITI:
            errs.append(f"{lab}: etichetta '{a.get('etichetta')}' non ammessa (etichette di lavoro: {', '.join(sorted(AMBITI))})")
        fs = a["fatto"].get("status") if vc.check_fact(a["fatto"], f"{lab}, fatto", errs, EL_STATUSES) else None
        links = a.get("fonti_ids")
        verified_link = False
        if not isinstance(links, list) or any(not isinstance(x, str) for x in links):
            errs.append(f"{lab}: fonti_ids deve essere un elenco di id di fonti_da_consultare")
        else:
            if len(set(links)) != len(links):
                errs.append(f"{lab}: fonti_ids contiene voci duplicate")
            for x in links:
                if x not in fonti_ids:
                    errs.append(f"{lab}: fonti_ids contiene '{x}', che non è l'id di una voce di fonti_da_consultare")
                elif vc.fonte_ok(by_id, x):
                    verified_link = True
        expected = ({"fatto"} if fs in OPEN_EL else set()) | (set() if verified_link else {"fonte_nazionale"})
        lac = a.get("lacune")
        if not isinstance(lac, list) or any(not isinstance(x, str) for x in lac):
            errs.append(f"{lab}: lacune deve essere un elenco di nomi")
        else:
            bad = [x for x in lac if x not in LACUNE]
            if bad:
                errs.append(f"{lab}: lacune contiene nomi non ammessi ({', '.join(map(str, bad))}; ammessi: {', '.join(sorted(LACUNE))})")
            if len(set(lac)) != len(lac):
                errs.append(f"{lab}: lacune contiene voci duplicate")
            if set(lac) - set(bad) != expected:
                errs.append(f"{lab}: lacune non coerenti: devono elencare esattamente fatto (se MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI) "
                            f"e fonte_nazionale (se nessuna fonte collegata è esaminata) (attese: {', '.join(sorted(expected)) or 'nessuna'})")
        if isinstance(a.get("id"), str):
            el_status[f"{a['id']}.fatto"] = fs
        if fs in OPEN_EL:
            any_open = True
        if fs not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") or expected:
            closed_all = False
    amb_known = bool([a for a in doc["ambiti"] if isinstance(a, dict)])
    vc.unique_ids(doc["ambiti"], "ambiti", errs)

    # --- domande, rinvii ---
    targets = {"stato_membro": st_membro, "ambiti": "DICHIARATO" if amb_known else "MANCANTE", "procedimento_autorita_dichiarato": st_proc}
    for k, s in el_status.items():
        targets.setdefault(k, s)
    for it in doc["fonti_da_consultare"]:
        if isinstance(it, dict) and isinstance(it.get("id"), str):
            targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "ambiti"], errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(v_membro,
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)
    proc = doc["procedimento_autorita_dichiarato"]
    if (not na_state and proc.get("status") in vc.KNOWN and proc.get("value") is True
            and not any(isinstance(r, dict) and r.get("skill") == PROCEEDINGS for r in doc["rinvii"])):
        errs.append(f"rinvii: l'utente dichiara un procedimento dell'autorità: serve il rinvio testuale a {PROCEEDINGS}")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    if st_membro == "NON_APPLICABILE":
        na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)"
    elif other_state:
        na = "Stato membro dichiarato diverso dall'Italia: la skill riguarda solo le specificità italiane"
    else:
        na = None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa se la skill si applichi (Italia solo se dichiarata)"
    elif not amb_known:
        blocked_data = "nessun ambito dichiarato: perimetro ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if st_proc not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE"):
        blockers.append("procedimento dell'autorità non dichiarato")
    if not closed_all:
        blockers.append("lacune negli ambiti (fatti aperti o fonti nazionali non esaminate)")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_italy.py", validate))
