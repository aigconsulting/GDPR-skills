#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-dpo (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_dpo.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), gli otto fatti
dichiarati su designazione e posizione del responsabile della protezione dei dati (designazione,
data, figura interna o esterna, comunicazione all'autorità e relativa data, compiti, risorse,
indipendenza dichiarata: date reali AAAA, AAAA-MM o AAAA-MM-GG, mai testo libero), documenti con
copertura (integrale, estratto, solo indice) e riferimenti `copre` esistenti, VERIFICATO solo se
coperto da un documento esaminato, lacune coerenti con gli stati, fonti da consultare per
CATEGORIA, esito determinato dalle regole, assenza di giudizi sull'obbligo di nomina, sull'indipendenza,
sui conflitti d'interesse e sulle risorse, di conclusioni, norme, importi e termini a memoria e di
dati personali di persone fisiche. Con Stato membro non dichiarato come Italia le fonti restano per
categoria, senza nominare fonti o autorità italiane. NON valuta se la nomina sia dovuta né se la
posizione del responsabile sia indipendente e NON verifica che i documenti esistano o dicano
quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-dpo"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
FIGURE = {"interno", "esterno"}
DOC_CATEGORIE = {"atto_designazione", "comunicazione_autorita", "contratto_incarico", "descrizione_compiti",
                 "organigramma", "altro"}
# nome del fatto -> modalità di controllo del valore
FATTI = {"designazione": "boolean", "data_designazione": "date", "figura": "enum", "comunicazione_autorita": "boolean",
         "data_comunicazione": "date", "compiti": "text", "risorse": "text", "indipendenza_dichiarata": "text"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "ente", "fatti",
            "documenti", "lacune", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("documenti", "lacune", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("documenti", "lacune", "fonti_da_consultare", "questions")
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
DERIVATI_DESIGNAZIONE = ("data_designazione", "figura", "comunicazione_autorita", "data_comunicazione", "compiti", "risorse",
                         "indipendenza_dichiarata")
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

# Obbligo di nomina, indipendenza, conflitti d'interesse, risorse: mai valutati dalla skill.
EXTRA_KEY_PARTS = ("conflitt", "nomina_dovut", "nomina_valid", "idoneit", "competenz_valut")
EXTRA_EXACT = {"indipendenza", "indipendente", "conflitto", "conflitto_interessi", "nomina_obbligatoria"}
_DPO = r"(?:il\s+|lo\s+|la\s+)?(?:dpo|rpd|responsabile (?:della )?protezione dei dati|referente privacy)"
EXTRA_ASSERTIVE = [
    rf"\b{_DPO}\s+(è|risulta|appare|sarebbe|resta)\s+(non\s+)?(indipendent\w+|autonom\w+|in conflitto|compatibil\w+|incompatibil\w+|"
    r"idone\w+|competent\w+|qualificat\w+|valid\w+|nominat\w+ correttamente)",
    r"\b(l'|la\s+)?indipendenza\s+(è|risulta|appare|sarebbe|resta)\s+(non\s+)?(garantit\w+|assicurat\w+|rispettat\w+|effettiv\w+|compromess\w+|pregiudicat\w+|preservat\w+)",
    r"\b(c'è|ci sono|vi è|vi sono|sussist\w+|esist\w+|emerg\w+|configur\w+)\s+(un\s+|dei\s+|alcun\w+\s+)?(possibil\w+\s+)?conflitt\w+\s+d'interess\w+",
    r"\b(è|sono|risulta|risultano)\s+(in\s+)?conflitto\s+d'interess\w+",
    r"\b(è|risulta|sarebbe|resta)\s+(non\s+)?(obbligatori\w+|dovut\w+|necessari\w+|facoltativ\w+|opportun\w+)\s+(la\s+|una\s+)?(nomin\w+|designazion\w+)",
    r"\b(la\s+)?(nomina|designazione)\s+(è|risulta|sarebbe|resta)\s+(non\s+)?(obbligatori\w+|dovut\w+|necessari\w+|facoltativ\w+|opportun\w+|valid\w+|corrett\w+|regolar\w+|legittim\w+)",
    r"\b(non\s+)?(dovete|dovrete|siete tenuti a|avete l'obbligo di|rientrate fra i soggetti tenuti a)\s+(nominare|designare)\b",
    r"\b(le\s+)?risorse\s+(sono|risultano|appaiono)\s+(non\s+)?(\w+\s+)?(sufficient\w+|adegua\w+|bast\w+|insufficient\w+|congru\w+)",
    r"\bnon\s+(è|sarebbe)\s+(necessario|obbligatorio|dovuto)\s+(nominare|designare)\b",
]
EXTRA_WORDS = [r"\bcongru\w+", r"\bregolar\w+", r"\blegittim\w+", r"\bcompatibil\w+", r"\bincompatibil\w+"]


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
    if not vc.check_fact(doc["ente"], "ente", errs, vc.FACT_STATUSES):
        return errs
    st_membro, st_ente = doc["stato_membro"].get("status"), doc["ente"].get("status")
    na_state = st_membro == "NON_APPLICABILE"

    # --- fatti su designazione e posizione ---
    fatti = doc["fatti"]
    f_status, f_ok = {}, True
    if not vc.keys_exact(fatti, set(FATTI), "fatti", errs):
        return errs
    for name, kind in FATTI.items():
        o = fatti[name]
        kw = {"boolean": {"boolean": True}, "date": {"date": True}, "enum": {"enum": FIGURE}, "text": {}}[kind]
        if vc.check_fact(o, f"fatto {name}", errs, EL_STATUSES, **kw):
            f_status[name] = o.get("status")
        else:
            f_ok = False
    if not f_ok:
        return errs
    des = fatti["designazione"]
    if des.get("value") is False and des.get("status") in vc.KNOWN:
        # Designazione dichiarata false: tutti i fatti che ne derivano sono NON_APPLICABILE, con nota che cita la dichiarazione.
        for dep in DERIVATI_DESIGNAZIONE:
            if fatti[dep].get("status") != "NON_APPLICABILE":
                errs.append(f"fatto {dep}: la designazione è dichiarata false: il fatto è NON_APPLICABILE (value null, nota che cita "
                            f"la dichiarazione), non {fatti[dep].get('status')}")
    if fatti["comunicazione_autorita"].get("value") is False and fatti["data_comunicazione"].get("value") is not None:
        errs.append("fatto data_comunicazione: la comunicazione è dichiarata false: la data resta null")
    if na_state:
        for name in FATTI:
            if fatti[name].get("status") not in ("MANCANTE", "NON_APPLICABILE"):
                errs.append(f"fatto {name}: con Stato membro NON_APPLICABILE i fatti non si compilano (MANCANTE o NON_APPLICABILE)")

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- documenti con copertura e riferimenti ---
    vc.check_evidenze(doc["documenti"], DOC_CATEGORIE, errs, name="documento", extra_keys={"copertura", "copre"})
    vc.check_copertura(doc["documenti"], errs, "documento", estratto_verificato=True)
    cover = vc.check_copre(doc["documenti"], set(FATTI), errs, "documento")
    vc.check_verified_covered(f_status, cover, errs, label="fatto")
    vc.unique_ids(doc["documenti"], "documenti", errs)

    # --- lacune: elenco esatto dei fatti aperti ---
    expected = set() if na_state else {k for k, s in f_status.items() if s in OPEN_EL}
    lac = doc["lacune"]
    if any(not isinstance(x, str) for x in lac):
        errs.append("lacune: elenco di nomi di fatti")
    else:
        bad = [x for x in lac if x not in FATTI]
        if bad:
            errs.append(f"lacune contiene nomi non ammessi ({', '.join(bad)}; ammessi: {', '.join(FATTI)})")
        if len(set(lac)) != len(lac):
            errs.append("lacune contiene voci duplicate")
        if set(lac) - set(bad) != expected:
            errs.append("lacune non coerenti con gli stati: devono elencare esattamente i fatti MANCANTE, DA_CONFERMARE, NON_VERIFICABILE "
                        f"o CONFLITTO_FONTI (attese: {', '.join(sorted(expected)) or 'nessuna'})")

    # --- domande, rinvii ---
    targets = {"stato_membro": st_membro, "ente": st_ente}
    targets.update(f_status)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "ente"], errs, doc=doc)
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
    elif st_ente in unknown:
        blocked_data = "soggetto della scheda non noto: perimetro ignoto"
    stuck_what = [k for k, s in (("stato_membro", st_membro), ("ente", st_ente)) if s in stuck] + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN or st_ente not in vc.KNOWN:
        blockers.append("Stato membro o soggetto non noti")
    if any(s not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") for s in f_status.values()):
        blockers.append("fatti su designazione e posizione mancanti, da confermare o in conflitto")
    if any(isinstance(d, dict) and d.get("status") != "VERIFICATO" for d in doc["documenti"]):
        blockers.append("documenti non forniti, non esaminati o senza copertura sufficiente")
    vc.sources_blockers(cats, CATEGORIE, ESSENZIALI_FONTI, blockers)
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        vc.require_all_categories(cats, CATEGORIE, errs)
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_dpo.py", validate))
