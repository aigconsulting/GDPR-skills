#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-lawful-basis (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_lawful_basis.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), trattamenti con la
base giuridica SOLO dichiarata dall'utente (o letta in un documento esaminato) e le condizioni
dichiarate, dati particolari come fatto dichiarato con la condizione dichiarata a parte, documenti con
copertura (integrale, estratto, solo indice), lacune per voce coerenti con gli stati, fonti da
consultare per CATEGORIA, esito determinato dalle regole, assenza di basi proposte o scelte dalla
skill, di giudizi sulla validità del consenso o sulla prevalenza dell'interesse legittimo, di
conclusioni di conformità, di norme, importi e termini a memoria e di dati personali di persone
fisiche. Con Stato membro non dichiarato come Italia le fonti restano per categoria, senza nominare
fonti o autorità italiane. NON sceglie né qualifica la base, NON valuta consenso o bilanciamento e NON
verifica che i documenti esistano o dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-lawful-basis"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
# Etichette neutre per la base come dichiarata dall'utente; la skill non sceglie né propone.
BASI = {"consenso", "contratto", "obbligo_legale", "interessi_vitali", "compito_interesse_pubblico",
        "interesse_legittimo", "altra_base_dichiarata"}
DOC_CATEGORIE = {"registro_trattamenti", "modulo_consenso", "nota_interna", "altro"}
TEXT_ELEMENTS = ("finalita", "condizioni_dichiarate", "condizione_dati_particolari")
ELEMENTS = ("finalita", "base_dichiarata", "condizioni_dichiarate", "dati_particolari", "condizione_dati_particolari")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "trattamenti",
            "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("trattamenti", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("trattamenti", "documenti", "fonti_da_consultare", "questions")
TRATT_KEYS = {"id", "nome"} | set(ELEMENTS) | {"documento_ids", "lacune"}
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
NA_ELEMENTS = {"condizioni_dichiarate", "condizione_dati_particolari"}
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

# Scelta, qualificazione e giudizi sulla base: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("valid", "prevalen", "bilanciament", "base_corret", "base_consigliat", "base_propost", "base_suggerit",
                   "base_scelt", "base_idone", "liceit", "fondat", "idone")
EXTRA_EXACT = {"lawful_basis", "basi_giuridiche", "base_giuridica", "base"}
EXTRA_ASSERTIVE = [
    r"\b(il\s+)?consenso\s+(è|risulta|appare|sarebbe|resta|rimane)\s+(non\s+)?(valid\w+|invalid\w+|libero|libera|specific\w+|informat\w+|"
    r"inequivocabil\w+|esplicit\w+|granular\w+|revocabil\w+|sufficient\w+|adegua\w+|idone\w+)",
    r"\bconsenso\s+(non\s+)?(valido|invalido|libero|valida|invalida)\b",
    r"\b(l')?interesse\s+legittimo\s+(prevale|non\s+prevale|è\s+(prevalente|valido|legittimo|giustificat\w+|ammess\w+)|risulta\s+\w+)",
    r"\binteress\w+\s+(dell'interessato|degli\s+interessati)\s+(prevalg\w+|prevale|non\s+prevalg\w+)",
    # «la base giuridica è indicata/riportata/dichiarata nel documento» attribuisce la base a chi la dichiara: ammessa.
    r"\b(la\s+)?base\s+giuridica\s+(corretta|idonea|appropriata|giusta|adatta|più\s+adatta|è|risulta|sarebbe|va|deve)\b"
    r"(?!\s+(?:stata\s+)?(?:indicat|riportat|dichiarat|scritt|menzionat|annotat|registrat)\w*)",
    r"\b(è|risulta|sarebbe|appare)\s+(la\s+)?(base|condizione)\s+(corretta|idonea|appropriata|giusta|adatta)\b",
    r"\b(il\s+)?trattamento\s+(è|risulta|appare|sarebbe)\s+(non\s+)?(lecit\w+|illecit\w+|legittim\w+|fondat\w+|ammissibil\w+)",
    r"\b(utilizzate|usate|adottate|scegliete|applicate)\s+"
    r"(il\s+|la\s+|l')?(consenso|contratto|interesse\s+legittimo|obbligo\s+legale|base)\b",
    r"\b(si\s+applica|si\s+configura|ricorre|sussiste)\s+(la\s+|il\s+|l')?(base|condizione|consenso|interesse)\b",
    r"\bbasta\s+(il\s+)?consenso\b",
]
EXTRA_WORDS = [r"\bvalid[aeio]\b", r"\bvalidit\w+", r"\binvalid\w+", r"\bprevale\w*", r"\bprevalen\w+", r"\bfondat\w+",
               r"\blecit\w+", r"\billecit\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS, EXTRA_EXACT)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = repo_skills() if skills is None else set(skills)

    if not vc.check_fact(doc["stato_membro"], "stato_membro", errs, EL_STATUSES):
        return errs
    st_membro = doc["stato_membro"].get("status")

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- documenti citati o forniti (copertura) ---
    doc_ids = vc.check_evidenze(doc["documenti"], DOC_CATEGORIE, errs, name="documento", extra_keys={"copertura"})
    vc.check_copertura(doc["documenti"], errs, "documento")
    doc_status = {d.get("id"): d.get("status") for d in doc["documenti"] if isinstance(d, dict)}

    # --- trattamenti: base giuridica solo dichiarata o letta ---
    el_status = {}
    closed_all = True
    for i, t in enumerate(doc["trattamenti"], 1):
        lab = f"trattamento {i}"
        if not vc.keys_exact(t, TRATT_KEYS, lab, errs):
            closed_all = False
            continue
        if vc.is_placeholder(t.get("nome")):
            errs.append(f"{lab}: nome reale richiesto (trattamento con le parole dell'utente)")
        st_map = {}
        for el in ("finalita", "condizioni_dichiarate", "condizione_dati_particolari"):
            ok = vc.check_fact(t[el], f"{lab}, {el}", errs, EL_STATUSES)
            if ok:
                st_map[el] = t[el].get("status")
                if st_map[el] == "NON_APPLICABILE" and el not in NA_ELEMENTS:
                    errs.append(f"{lab}, {el}: NON_APPLICABILE non ammesso per questo elemento")
        if vc.check_fact(t["base_dichiarata"], f"{lab}, base_dichiarata", errs, vc.FACT_STATUSES, enum=BASI):
            st_map["base_dichiarata"] = t["base_dichiarata"].get("status")
        if vc.check_fact(t["dati_particolari"], f"{lab}, dati_particolari", errs, vc.FACT_STATUSES, boolean=True):
            st_map["dati_particolari"] = t["dati_particolari"].get("status")
        dp = t["dati_particolari"] if isinstance(t["dati_particolari"], dict) else {}
        cp = t["condizione_dati_particolari"] if isinstance(t["condizione_dati_particolari"], dict) else {}
        if dp.get("status") in vc.KNOWN and dp.get("value") is False and cp.get("status") != "NON_APPLICABILE":
            errs.append(f"{lab}, condizione_dati_particolari: dati particolari dichiarati assenti: la condizione è NON_APPLICABILE "
                        "con value null e nota che cita il messaggio")
        if dp.get("status") in vc.KNOWN and dp.get("value") is True and cp.get("status") == "NON_APPLICABILE":
            errs.append(f"{lab}, condizione_dati_particolari: dati particolari dichiarati presenti: la condizione non è NON_APPLICABILE "
                        "(dichiarata, o MANCANTE se l'utente non la indica)")
        if isinstance(t["condizioni_dichiarate"], dict):
            vc.no_digits(t["condizioni_dichiarate"].get("value"), f"{lab}, condizioni_dichiarate", errs)
        ids = t.get("documento_ids")
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
            errs.append(f"{lab}: documento_ids deve essere un elenco di id di documenti")
            ids = []
        else:
            for x in ids:
                if x not in doc_ids:
                    errs.append(f"{lab}: documento_ids '{x}' non è l'id di un documento")
            if len(set(ids)) != len(ids):
                errs.append(f"{lab}: documento_ids contiene voci duplicate")
        if any(s == "VERIFICATO" for s in st_map.values()) and not any(doc_status.get(x) == "VERIFICATO" for x in ids):
            errs.append(f"{lab}: un elemento VERIFICATO richiede in documento_ids almeno un documento VERIFICATO "
                        "(fornito, esaminato, con copertura e data completa)")
        if isinstance(t.get("id"), str):
            for el, s in st_map.items():
                el_status[f"{t['id']}.{el}"] = s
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
    trat_known = bool([t for t in doc["trattamenti"] if isinstance(t, dict)])
    targets = {"stato_membro": st_membro, "trattamenti": "DICHIARATO" if trat_known else "MANCANTE"}
    for k, s in el_status.items():
        targets.setdefault(k, s)
    for coll in ("fonti_da_consultare", "documenti"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    na_state = st_membro == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "trattamenti"], errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(doc["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not trat_known:
        blocked_data = "nessun trattamento dichiarato: perimetro della scheda ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if not closed_all:
        blockers.append("lacune nelle voci (finalità, base dichiarata, condizioni o dati particolari mancanti, da confermare o in conflitto)")
    if any(isinstance(d, dict) and d.get("status") not in ("VERIFICATO", "NON_APPLICABILE") for d in doc["documenti"]):
        blockers.append("documenti citati non forniti, non esaminati o con copertura insufficiente")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_lawful_basis.py", validate))
