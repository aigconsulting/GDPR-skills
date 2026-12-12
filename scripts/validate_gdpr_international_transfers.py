#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-international-transfers (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_international_transfers.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), registro dei
trasferimenti con Paese di destinazione, categorie di dati, finalità e strumento SOLO dichiarati o letti
(un solo Paese per trasferimento; lo strumento è un'etichetta di lavoro, non l'elenco normativo:
`strumenti_etichette_di_lavoro` deve essere true), soggetti collegati per id esistente, documenti con
copertura (integrale, estratto, solo indice) e riferimenti `copre` esistenti, VERIFICATO solo se
coperto da un documento esaminato, lacune per trasferimento coerenti con gli stati, fonti da
consultare per CATEGORIA, esito determinato dalle regole, assenza di giudizi sull'adeguatezza del Paese
o dello strumento, sulla liceità del trasferimento, di elenchi di Paesi, norme, importi e termini a
memoria e di dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti
restano per categoria, senza nominare fonti o autorità italiane. NON valuta l'adeguatezza di Paesi o
strumenti e NON verifica che documenti, Paesi o strumenti esistano o dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-international-transfers"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita", "atti_istituzioni_ue"}
ESSENZIALI_FONTI = ("testo_regolamento", "atti_istituzioni_ue")
# Etichette di lavoro dello strumento dichiarato dall'utente: NON sono l'elenco normativo.
STRUMENTI = {"decisione_dichiarata", "clausole_tipo_dichiarate", "regole_vincolanti_dichiarate", "deroga_dichiarata",
             "altro_dichiarato", "nessuno_dichiarato"}
DOC_CATEGORIE = {"accordo_trasferimento", "allegato_garanzie", "documentazione_valutazione", "registro_interno", "altro"}
TEXT_ELEMENTS = ("paese_destinazione", "categorie_dati", "finalita")
ELEMENTS = ("esportatore", "importatore") + TEXT_ELEMENTS + ("strumento",)
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "strumenti_etichette_di_lavoro",
            "soggetti", "trasferimenti", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("soggetti", "trasferimenti", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("soggetti", "trasferimenti", "documenti", "fonti_da_consultare", "questions")
SOGGETTO_KEYS = {"id", "nome", "descrizione"}
TRASF_KEYS = {"id", "nome", "esportatore_id", "importatore_id", "strumento", "lacune"} | set(TEXT_ELEMENTS)
STRUM_KEYS = {"etichetta", "descrizione"} | vc.META
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

# Adeguatezza di Paesi e strumenti, liceità del trasferimento, elenchi di Paesi: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("paesi", "elenco_paes", "liceit", "legittim", "valid")
EXTRA_EXACT = {"paese_adeguato", "garanzie", "garanzie_adeguate", "paesi_adeguati", "strumento_corretto", "strumento_idoneo"}
_OK = r"(lecit\w+|illecit\w+|legittim\w+|adegua\w+|sicur\w+|insicur\w+|valid\w+|invalid\w+|permess\w+|ammess\w+|consentit\w+|vietat\w+|idone\w+|sufficient\w+|efficac\w+|corrett\w+)"
EXTRA_ASSERTIVE = [
    rf"\btrasferiment\w+\s+(è|sono|risulta|risultano|appare|sarebbe)\s+(non\s+)?{_OK}",
    rf"\b(il\s+|lo\s+)?(Paese|Stato|destinatario|importatore)\s+(terzo\s+)?(è|risulta|appare|sarebbe)\s+(non\s+)?{_OK}",
    rf"\b(lo\s+|gli\s+)?(strument\w+|clausol\w+|garanzi\w+|accord\w+|decision\w+|regole|deroga|deroghe)\s+(è|sono|risulta|risultano|appare|appaiono|sarebbe|sarebbero)\s+(non\s+)?{_OK}",
    r"\b(si può|si possono|potete|puoi|è possibile|non si può|non potete|è vietato|è consentito)\s+(trasferire|trasmettere|inviare|esportare)\b",
    r"\b(serve|occorre|è necessari\w+|è richiest\w+|bisogna fare)\s+(una\s+|la\s+)?(valutazion\w+|analisi)\s+(supplementar\w+|di impatto del trasferimento)",
    r"\b(garantisce|garantiscono|garantito|garantiti)\s+(la\s+|il\s+|le\s+|i\s+)?(conformità|sicurezza|riservatezza|protezione|liceità)",
    r"\b(adottate|firmate|scegliete|utilizzate|usate)\s+(le\s+|lo\s+|la\s+)?(clausol\w+|strument\w+|decision\w+|regole)\b",
]
EXTRA_WORDS = [r"\binsicur\w+", r"\billecit\w+", r"\bvalid[aeio]\b", r"\binvalid\w+", r"\bpermess\w+", r"\bvietat\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def _strumento(o, lab, errs):
    if not vc.keys_exact(o, STRUM_KEYS, lab, errs):
        return None
    et, de = o.get("etichetta"), o.get("descrizione")
    if et is not None and et not in STRUMENTI:
        errs.append(f"{lab}: etichetta '{et}' non ammessa (etichette di lavoro: {', '.join(sorted(STRUMENTI))} oppure null)")
    vc.opt_text(de, f"{lab}: descrizione", errs)
    st = o.get("status")
    vc.check_meta(o, lab, errs, EL_STATUSES, et is not None)
    if et is None and de is not None:
        errs.append(f"{lab}: descrizione senza etichetta: dichiarare prima lo strumento (altrimenti descrizione null)")
    if et == "nessuno_dichiarato" and de is not None:
        errs.append(f"{lab}: nessuno_dichiarato richiede descrizione null")
    if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE", "DA_CONFERMARE") and (et is not None or de is not None):
        errs.append(f"{lab}: {st} richiede etichetta e descrizione null (lo strumento non si assegna per inferenza)")
    return st


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS, EXTRA_EXACT)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = repo_skills() if skills is None else set(skills)
    if doc["strumenti_etichette_di_lavoro"] is not True:
        errs.append("strumenti_etichette_di_lavoro: deve essere true (le etichette dello strumento sono di lavoro, non l'elenco normativo)")
    if not vc.check_fact(doc["stato_membro"], "stato_membro", errs, EL_STATUSES):
        return errs
    st_membro = doc["stato_membro"].get("status")
    na_state = st_membro == "NON_APPLICABILE"

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- soggetti ---
    for i, sg in enumerate(doc["soggetti"], 1):
        lab = f"soggetto {i}"
        if vc.keys_exact(sg, SOGGETTO_KEYS, lab, errs):
            if vc.is_placeholder(sg.get("nome")):
                errs.append(f"{lab}: nome reale richiesto (azienda o funzione, non persone fisiche)")
            vc.opt_text(sg.get("descrizione"), f"{lab}: descrizione", errs)
    sog_ids = vc.unique_ids(doc["soggetti"], "soggetti", errs)

    # --- documenti con copertura e riferimenti ---
    vc.check_evidenze(doc["documenti"], DOC_CATEGORIE, errs, name="documento", extra_keys={"copertura", "copre"})
    vc.check_copertura(doc["documenti"], errs, "documento", estratto_verificato=True)
    vc.unique_ids(doc["documenti"], "documenti", errs)

    # --- registro dei trasferimenti ---
    el_status, ver_tr, instr_declared, closed_all = {}, {}, {}, True
    for i, t in enumerate(doc["trasferimenti"], 1):
        lab = f"trasferimento {i}"
        if not vc.keys_exact(t, TRASF_KEYS, lab, errs):
            closed_all = False
            continue
        if vc.is_placeholder(t.get("nome")):
            errs.append(f"{lab}: nome reale richiesto (il flusso con le parole dell'utente)")
        st_map = {}
        for el in TEXT_ELEMENTS:
            if vc.check_fact(t[el], f"{lab}, {el}", errs, EL_STATUSES):
                st_map[el] = t[el].get("status")
        pv = t["paese_destinazione"].get("value") if isinstance(t["paese_destinazione"], dict) else None
        if isinstance(pv, str) and any(c in pv for c in ",;/"):
            errs.append(f"{lab}, paese_destinazione: un solo Paese per trasferimento come dichiarato (più Paesi: più trasferimenti, senza elenchi)")
        st_map["strumento"] = _strumento(t["strumento"], f"{lab}, strumento", errs) if isinstance(t["strumento"], dict) else None
        for role in ("esportatore", "importatore"):
            sid = t.get(f"{role}_id")
            if sid is not None and (not isinstance(sid, str) or sid not in sog_ids):
                errs.append(f"{lab}: {role}_id '{sid}' non è l'id di un soggetto")
            st_map[role] = "DICHIARATO" if sid is not None else "MANCANTE"
        if t.get("esportatore_id") is not None and t.get("esportatore_id") == t.get("importatore_id"):
            errs.append(f"{lab}: esportatore e importatore dichiarati coincidono (soggetti distinti)")
        tid = t.get("id")
        if isinstance(tid, str):
            for el, s in st_map.items():
                el_status[f"{tid}.{el}"] = s
            ver_tr[tid] = "VERIFICATO" if any(s == "VERIFICATO" for s in st_map.values()) else None
            if isinstance(t["strumento"], dict):
                et = t["strumento"].get("etichetta")
                instr_declared[tid] = et is not None and et != "nessuno_dichiarato"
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
                errs.append(f"{lab}: lacune non coerenti con gli stati: devono elencare esattamente gli elementi mancanti, da confermare, "
                            f"non verificabili o in conflitto, e i soggetti non collegati (attese: {', '.join(sorted(expected)) or 'nessuna'})")
        if expected:
            closed_all = False
    tr_ids = vc.unique_ids(doc["trasferimenti"], "trasferimenti", errs)
    cover = vc.check_copre(doc["documenti"], tr_ids, errs, "documento")
    vc.check_verified_covered(ver_tr, cover, errs, label="trasferimento")
    no_instr_doc = any(declared and not any(d.get("status") == "VERIFICATO" and d.get("examined") is True for d in cover.get(tid, []))
                       for tid, declared in instr_declared.items())

    # --- domande, rinvii ---
    tr_known = bool([t for t in doc["trasferimenti"] if isinstance(t, dict)])
    targets = {"stato_membro": st_membro, "trasferimenti": "DICHIARATO" if tr_known else "MANCANTE"}
    for k, s in el_status.items():
        targets.setdefault(k, s)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_questions = [] if na_state else ["stato_membro", "trasferimenti"]
    vc.check_questions(doc["questions"], targets, na_questions, errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(doc["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"documento {i}: descrizione", d.get("descrizione")) for i, d in enumerate(doc["documenti"], 1) if isinstance(d, dict)],
                         errs)

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not tr_known:
        blocked_data = "nessun trasferimento dichiarato: perimetro del registro ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if not closed_all:
        blockers.append("lacune nei trasferimenti (elementi mancanti, da confermare o in conflitto)")
    if any(isinstance(d, dict) and d.get("status") != "VERIFICATO" for d in doc["documenti"]):
        blockers.append("documenti non forniti, non esaminati o senza copertura sufficiente")
    if no_instr_doc:
        blockers.append("strumento dichiarato senza un documento esaminato che copra il trasferimento")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_international_transfers.py", validate))
