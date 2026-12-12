#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-garante-proceedings (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_garante_proceedings.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati dal vocabolario
skills-core 0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e
datata; DICHIARATO con riferimento e mai con fonte esaminata; CONFLITTO_FONTI solo con due
fonti documentali distinte), scadenze solo lette dall'atto esaminato o dichiarate dall'utente
(mai calcolate), esito (COMPLETO / PARZIALE / BLOCCATO_DA_DATI / BLOCCATO_DA_FONTI) coerente con
i dati, assenza di campi e formule di conclusione (conformità, esito, sanzioni, importi, norme
citate a memoria) e rinvii solo a skill esistenti del repo, come testo. NON valuta la
correttezza giuridica, NON verifica che l'atto o i documenti esistano o dicano quanto riportato,
NON legge gli allegati e NON sa se la scheda rispecchia davvero il messaggio dell'utente.
"""
import datetime, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SELF = "gdpr-garante-proceedings"
ORCHESTRATOR = "gdpr-orchestrator"

STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
OPEN = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE"}
ASKABLE = OPEN | {"CONFLITTO_FONTI"}  # dati su cui ha senso una domanda (anche: quale copia fa fede)
REQUEST = "RICHIESTA_DOCUMENTO"  # documento citato e non fornito, che una domanda chiede di incollare
ESSENTIAL_KEYS = ("giurisdizione_italiana", "ruolo", "atto_ricevuto")
MAX_QUESTIONS = 3

ATTO_TIPI = {"reclamo", "richiesta_informazioni", "ispezione"}
RUOLI = {"titolare", "responsabile"}
ORIGINI_ATTO = {"atto", "dichiarato_utente"}
ORIGINI_DOC = {"indicato_dall_atto", "dichiarato_utente", "proposto"}
USI_CANALE = {"ricezione", "trasmissione", "comunicazione_interna"}

# Segnaposto: rifiutato il valore INTERO (senza spazi, punteggiatura, maiuscole).
PLACEHOLDERS = {"nd", "na", "nonindicato", "nonindicata", "nonindicati", "nonindicate", "nonspecificato",
                "nonspecificata", "ignoto", "ignota", "unknown", "tbd", "tba", "todo", "dadefinire",
                "dacompilare", "xxx", "loremipsum", "null", "none", "nessuno", "boh"}

TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "giurisdizione_italiana",
            "ruolo", "atto_ricevuto", "documenti", "scadenze", "ruoli_interni", "canali", "questions",
            "rinvii", "not_covered", "refused"}
META = {"status", "note", "examined", "source_ref", "data_fonte", "fonti"}
GIUR_KEYS = META | {"value"}
RUOLO_KEYS = META | {"value"}
ATTO_KEYS = META | {"tipo", "data_atto", "data_ricezione", "canale_ricezione"}
DOC_KEYS = {"id", "descrizione", "origine", "riferimento_atto", "fornito", "responsabile_interno"} | META
SCAD_KEYS = {"id", "descrizione", "origine", "termine_testo", "data_scadenza", "riferimento_atto",
             "status", "note", "fonti"}
RUOLO_INT_KEYS = {"id", "funzione", "assegnatario", "status", "note"}
CANALE_KEYS = {"id", "canale", "uso", "origine", "riferimento_atto", "status", "note"}
FONTE_KEYS = {"source_ref", "examined", "data_fonte", "riportato"}
QUESTION_KEYS = {"id", "text", "resolves"}

# Campi che riportano testo LETTO dall'atto o da una fonte: ammessi riferimenti a norme e termini
# così come compaiono nella fonte; negli altri campi sono vietati (non si citano norme né termini a memoria).
SOURCE_TEXT_KEYS = {"source_ref", "riferimento_atto", "termine_testo", "riportato", "canale_ricezione"}

FORBIDDEN_KEY_PARTS = ("conform", "certific", "parere", "legal_opinion", "conclusion", "verdett",
                       "classific", "rischio", "risk", "complian", "sanzion", "importo", "prevision", "previst", "stimat",
                       "probabil", "calcol", "inviat", "invio", "trasmess", "strategia")
FORBIDDEN_KEYS_EXACT = {"base_giuridica", "lawful_basis", "esito_procedimento", "sent", "sanction"}
FORBIDDEN_PHRASES = [
    r"\b(è|sei|siete|siamo|risulta|risultano|sono)\s+(non\s+)?(conform|in regola|a norma)",
    r"\bnon\s+(c'è|ci sono|vi sono|ci sarebbero)\s+(problemi|criticità|violazioni)\b",
    r"\b(violazione|illecito|trattamento illecit\w+)\s+(accertat|confermat|sussiste)",
    r"\b(sar[àa]|verr[àa]|potrebbe essere|probabilmente)\s+(archiviat|sanzionat|multat|accolt|respint)",
    r"\b(esito|procedimento)\s+(favorevole|positivo|negativo|probabile|scontato)\b",
    r"\b(rischi|rischia|rischiate|rischiano|rischio)\w*\s+(di\s+)?(una\s+)?(sanzion|multa|ammenda)",
    r"\b(sanzion\w*|multa|ammenda)\s+(di|pari|fino|massima|minima)\b",
    r"€|\b(euro|eur)\b|\d\s*%",
    r"\b(la\s+)?(risposta|documentazione)\s+(è|risulta)\s+(sufficiente|adeguat|completa|corretta)",
]
NORM_RE = re.compile(r"\b(art\.?\s*\d|artt\.?\s*\d|articol[oi]\s+\d|d\.?\s?lgs\b|decreto legislativo|"
                     r"legge\s+n\.?\s*\d|l\.\s*n\.\s*\d|regolamento\s*\(?ue\)?\s*\d|considerando\s+\d)", re.I)
TERM_RE = re.compile(r"\b\d+\s*(ore|ora|giorni|giorno|mesi|mese|settimane|settimana|h)\b", re.I)
LINK_RE = re.compile(r"https?://|\]\(|\.md\b|\.\./|www\.", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def repo_skills():
    return sorted(p.parent.name for p in ROOT.glob("*/SKILL.md")
                  if p.parent.name not in (ORCHESTRATOR, SELF))


def is_placeholder(v):
    if not isinstance(v, str):
        return True
    s = re.sub(r"[\W_]+", "", v.casefold())
    return (not s) or s in PLACEHOLDERS


def parse_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def _norm_key(k):
    return re.sub(r"[^a-z0-9]+", "_", str(k).casefold()).strip("_")


def _walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield path + "/" + str(k), k, v
            yield from _walk(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")


def _strings_path(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings_path(v, path + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _strings_path(v, f"{path}[{i}]")


def _is_quoted(path):
    """Testi che CITANO la richiesta dell'utente: esclusi dal controllo sulle frasi."""
    return path == "/request_summary" or re.fullmatch(r"/refused\[\d+\]/request", path) is not None


def _is_source_text(path):
    return path.rsplit("/", 1)[-1] in SOURCE_TEXT_KEYS


def check_forbidden(scheda):
    errs = []
    for path, key, _ in _walk(scheda):
        n = _norm_key(key)
        if n in FORBIDDEN_KEYS_EXACT or any(p in n for p in FORBIDDEN_KEY_PARTS):
            errs.append(f"campo di conclusione o di azione non ammesso: {path}")
    for path, s in _strings_path(scheda):
        if _is_quoted(path):
            continue
        for rx in FORBIDDEN_PHRASES:
            if re.search(rx, s, re.I):
                errs.append(f"formula di conclusione, previsione o importo non ammessa: '{s[:60]}'")
                break
        if not _is_source_text(path):
            if NORM_RE.search(s):
                errs.append(f"norma citata fuori da un campo di fonte (riferimento_atto, termine_testo, source_ref): '{s[:60]}'")
            if TERM_RE.search(s):
                errs.append(f"termine in giorni/ore fuori da un campo di fonte (usare scadenze[].termine_testo): '{s[:60]}'")
    return errs


def _keys(obj, allowed, label, errs):
    if not isinstance(obj, dict):
        errs.append(f"{label}: atteso oggetto")
        return False
    extra, missing = sorted(set(obj) - allowed), sorted(allowed - set(obj))
    errs.extend(f"{label}: campo sconosciuto '{k}'" for k in extra)
    errs.extend(f"{label}: campo mancante '{k}' (usare null se il dato non c'è)" for k in missing)
    return not (extra or missing)


def _opt_text(v, label, errs):
    if v is not None and is_placeholder(v):
        errs.append(f"{label}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")


def _opt_date(v, label, errs):
    if v is not None and parse_date(v) is None:
        errs.append(f"{label}: usare null oppure una data reale AAAA-MM-GG")


def _check_fonti(fonti, label, errs):
    if not isinstance(fonti, list):
        errs.append(f"{label}: fonti deve essere un elenco")
        return
    refs = set()
    for i, f in enumerate(fonti, 1):
        if not _keys(f, FONTE_KEYS, f"{label}, fonte {i}", errs):
            continue
        if is_placeholder(f.get("source_ref")):
            errs.append(f"{label}, fonte {i}: source_ref reale richiesto")
        if f.get("examined") is not True:
            errs.append(f"{label}, fonte {i}: una fonte in conflitto deve essere esaminata (examined true)")
        if parse_date(f.get("data_fonte")) is None:
            errs.append(f"{label}, fonte {i}: data_fonte reale AAAA-MM-GG richiesta")
        if is_placeholder(f.get("riportato")):
            errs.append(f"{label}, fonte {i}: riportato (ciò che la fonte dice) reale richiesto")
        refs.add(f.get("source_ref"))
    if len(refs) < 2:
        errs.append(f"{label}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte")


def check_meta(o, label, errs, allowed, value_present, *, value_allowed_statuses=None,
               value_needs_value=True, has_examined=True):
    """Regole comuni stato/evidenza. `o` ha già le chiavi esatte."""
    st = o.get("status")
    if st not in STATUSES:
        errs.append(f"{label}: stato '{st}' fuori dal vocabolario skills-core 0.4.0")
        return
    if st not in allowed:
        errs.append(f"{label}: stato {st} non ammesso in questa sezione (ammessi: {', '.join(sorted(allowed))})")
    _opt_text(o.get("note"), f"{label}: note", errs)
    if has_examined:
        ex = o.get("examined")
        if not isinstance(ex, bool):
            errs.append(f"{label}: examined deve essere true o false")
            ex = False
        _opt_text(o.get("source_ref"), f"{label}: source_ref", errs)
        _opt_date(o.get("data_fonte"), f"{label}: data_fonte", errs)
        if ex:
            undated_ok = o.get("data_fonte") is None and st in ("DA_CONFERMARE", "NON_VERIFICABILE")
            if o.get("source_ref") is None or (o.get("data_fonte") is None and not undated_ok):
                errs.append(f"{label}: " + "fonte esaminata richiede source_ref e data_fonte (un documento esaminato senza data ha data_fonte null solo con DA_CONFERMARE o NON_VERIFICABILE e nota che lo dice: i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO)")
            if st not in ("VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"):
                errs.append(f"{label}: examined true ma stato {st}: una fonte esaminata dà VERIFICATO (o DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI)")
        elif o.get("data_fonte") is not None:
            errs.append(f"{label}: data_fonte presente ma examined false (la data vale solo per una fonte esaminata)")
        if st == "VERIFICATO" and not ex:
            errs.append(f"{label}: VERIFICATO richiede una fonte esaminata (examined true, source_ref, data_fonte)")
    fonti = o.get("fonti", [])
    if st == "CONFLITTO_FONTI":
        _check_fonti(fonti, label, errs)
    elif fonti != []:
        errs.append(f"{label}: fonti ammesse solo con CONFLITTO_FONTI (altrimenti elenco vuoto)")
    if st == "DICHIARATO" and o.get("note") is None:
        errs.append(f"{label}: DICHIARATO richiede una nota che citi il messaggio dell'utente (e la sua data, se nota)")
    if st in ("DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "DECISIONE_APPROVATA") and o.get("note") is None:
        errs.append(f"{label}: {st} richiede una nota che ne spieghi il motivo o il riferimento")
    if value_needs_value:
        if st in ("VERIFICATO", "DICHIARATO") and not value_present:
            errs.append(f"{label}: {st} richiede il dato (null non è ammesso: usare MANCANTE)")
        if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") and value_present:
            errs.append(f"{label}: {st} richiede dato null (un dato MANCANTE non vale un valore)")


def _check_unique_ids(items, label, errs):
    seen = set()
    for it in items:
        i = it.get("id") if isinstance(it, dict) else None
        if is_placeholder(i):
            errs.append(f"{label}: id reale richiesto")
        elif i in seen:
            errs.append(f"{label}: id '{i}' duplicato")
        seen.add(i)
    return seen


def validate(scheda, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    skills = set(repo_skills() if skills is None else skills)
    if not isinstance(scheda, dict):
        return ["la scheda deve essere un oggetto JSON"]
    errs = check_forbidden(scheda)
    if not _keys(scheda, TOP_KEYS, "scheda", errs):
        return errs
    if scheda["scheda_version"] != "1.0":
        errs.append("scheda_version: atteso '1.0'")
    if is_placeholder(scheda["request_summary"]):
        errs.append("request_summary: testo reale richiesto")
    outcome, reason = scheda["outcome"], scheda["outcome_reason"]
    if outcome not in OUTCOMES:
        errs.append(f"outcome: '{outcome}' non ammesso (ammessi: {', '.join(sorted(OUTCOMES))})")
    if outcome == "COMPLETO":
        if reason is not None:
            errs.append("outcome_reason: deve essere null se l'esito è COMPLETO")
    elif outcome in OUTCOMES and (is_placeholder(reason) or len(reason.strip()) < 15):
        errs.append("outcome_reason: motivo reale (almeno 15 caratteri) richiesto se l'esito non è COMPLETO")
    lists = ("documenti", "scadenze", "ruoli_interni", "canali", "questions", "rinvii", "not_covered", "refused")
    bad = [k for k in lists if not isinstance(scheda[k], list)]
    for k in bad:
        errs.append(f"{k}: atteso elenco")
    if bad:
        return errs

    # --- fatti essenziali: giurisdizione, ruolo, atto ricevuto ---
    giur, ruolo, atto = scheda["giurisdizione_italiana"], scheda["ruolo"], scheda["atto_ricevuto"]
    giur_ok = _keys(giur, GIUR_KEYS, "giurisdizione_italiana", errs)
    ruolo_ok = _keys(ruolo, RUOLO_KEYS, "ruolo", errs)
    atto_ok = _keys(atto, ATTO_KEYS, "atto_ricevuto", errs)
    if not (giur_ok and ruolo_ok and atto_ok):
        return errs

    check_meta(giur, "giurisdizione_italiana", errs,
               {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_APPLICABILE"},
               giur.get("value") is not None, value_needs_value=False)
    gv, gs = giur.get("value"), giur.get("status")
    if gv is not None and not isinstance(gv, bool):
        errs.append("giurisdizione_italiana: value deve essere true, false o null")
    if gs in ("VERIFICATO", "DICHIARATO") and gv is not True:
        errs.append(f"giurisdizione_italiana: {gs} richiede value true (se la giurisdizione dichiarata non è italiana: value false e NON_APPLICABILE)")
    if gs == "NON_APPLICABILE" and gv is not False:
        errs.append("giurisdizione_italiana: NON_APPLICABILE richiede value false")
    if gv is False and gs != "NON_APPLICABILE":
        errs.append("giurisdizione_italiana: value false richiede stato NON_APPLICABILE (nota che cita il messaggio)")
    if gs in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE") and gv is not None:
        errs.append(f"giurisdizione_italiana: {gs} richiede value null (la giurisdizione non si presume)")

    # Giurisdizione dichiarata non italiana: la skill non si applica; ruolo e atto possono essere NON_APPLICABILE (con nota),
    # senza domande operative.
    na_giur = gs == "NON_APPLICABILE"
    na_extra = {"NON_APPLICABILE"} if na_giur else set()
    check_meta(ruolo, "ruolo", errs,
               {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "CONFLITTO_FONTI", "NON_VERIFICABILE"} | na_extra,
               ruolo.get("value") is not None)
    if ruolo.get("status") == "NON_APPLICABILE" and ruolo.get("value") is not None:
        errs.append("ruolo: NON_APPLICABILE richiede value null (nota che cita la giurisdizione dichiarata)")
    if ruolo.get("value") is not None and ruolo["value"] not in RUOLI:
        errs.append(f"ruolo: value '{ruolo['value']}' non ammesso (ammessi: {', '.join(sorted(RUOLI))} oppure null; altri ruoli: null con DA_CONFERMARE)")
    if ruolo.get("status") == "DA_CONFERMARE" and ruolo.get("value") is not None:
        errs.append("ruolo: DA_CONFERMARE richiede value null (il ruolo non si assegna per inferenza)")

    tv = atto.get("tipo")
    atto_has_value = tv is not None
    check_meta(atto, "atto_ricevuto", errs,
               {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "CONFLITTO_FONTI", "NON_VERIFICABILE"} | na_extra,
               atto_has_value, value_needs_value=atto.get("status") != "NON_APPLICABILE")
    if tv is not None and tv not in ATTO_TIPI:
        errs.append(f"atto_ricevuto: tipo '{tv}' non ammesso (ammessi: {', '.join(sorted(ATTO_TIPI))} oppure null)")
    _opt_date(atto.get("data_atto"), "atto_ricevuto: data_atto", errs)
    _opt_date(atto.get("data_ricezione"), "atto_ricevuto: data_ricezione", errs)
    _opt_text(atto.get("canale_ricezione"), "atto_ricevuto: canale_ricezione", errs)
    a_st = atto.get("status")
    if a_st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE") and any(
            atto.get(k) is not None for k in ("tipo", "data_atto", "data_ricezione")):
        errs.append(f"atto_ricevuto: {a_st} richiede tipo e date null")
    if a_st in ("VERIFICATO", "DICHIARATO") and atto.get("data_atto") is None:
        errs.append("atto_ricevuto: con tipo noto ma data_atto assente lo stato è DA_CONFERMARE (nota: data mancante), non " + str(a_st))
    d_atto, d_ric = parse_date(atto.get("data_atto")), parse_date(atto.get("data_ricezione"))
    if d_atto and d_ric and d_ric < d_atto:
        errs.append("atto_ricevuto: data_ricezione precedente a data_atto")
    atto_verified = a_st == "VERIFICATO" and atto.get("examined") is True

    # --- documenti ---
    docs = scheda["documenti"]
    ruoli_int = scheda["ruoli_interni"]
    ruolo_ids = set()
    for i, r in enumerate(ruoli_int, 1):
        lab = f"ruolo interno {i}"
        if not _keys(r, RUOLO_INT_KEYS, lab, errs):
            continue
        if is_placeholder(r.get("funzione")):
            errs.append(f"{lab}: funzione reale richiesta (funzione o ufficio, non un nome di persona)")
        _opt_text(r.get("assegnatario"), f"{lab}: assegnatario", errs)
        st = r.get("status")
        if st not in STATUSES:
            errs.append(f"{lab}: stato '{st}' fuori dal vocabolario skills-core 0.4.0")
            continue
        if st not in {"PROPOSTA", "DICHIARATO", "DECISIONE_APPROVATA", "MANCANTE", "DA_CONFERMARE"}:
            errs.append(f"{lab}: stato {st} non ammesso (ammessi: DECISIONE_APPROVATA, DICHIARATO, DA_CONFERMARE, MANCANTE, PROPOSTA)")
        _opt_text(r.get("note"), f"{lab}: note", errs)
        if st in ("DICHIARATO", "DECISIONE_APPROVATA", "DA_CONFERMARE") and r.get("note") is None:
            errs.append(f"{lab}: {st} richiede una nota con il riferimento (messaggio dell'utente o approvazione)")
        if st in ("DICHIARATO", "DECISIONE_APPROVATA") and r.get("assegnatario") is None:
            errs.append(f"{lab}: {st} richiede l'assegnatario (funzione o ufficio)")
        if st in ("PROPOSTA", "MANCANTE") and r.get("assegnatario") is not None:
            errs.append(f"{lab}: {st} richiede assegnatario null (la skill non assegna persone)")
    ruolo_ids = _check_unique_ids(ruoli_int, "ruoli_interni", errs)

    for i, d in enumerate(docs, 1):
        lab = f"documento {i}"
        if not _keys(d, DOC_KEYS, lab, errs):
            continue
        if is_placeholder(d.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta")
        og = d.get("origine")
        if og not in ORIGINI_DOC:
            errs.append(f"{lab}: origine '{og}' non ammessa (ammesse: {', '.join(sorted(ORIGINI_DOC))})")
        _opt_text(d.get("riferimento_atto"), f"{lab}: riferimento_atto", errs)
        if not isinstance(d.get("fornito"), bool):
            errs.append(f"{lab}: fornito deve essere true o false")
        check_meta(d, lab, errs, {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE",
                                  "PROPOSTA", "NON_APPLICABILE"}, True, value_needs_value=False)
        st = d.get("status")
        if og == "indicato_dall_atto":
            if not atto_verified:
                errs.append(f"{lab}: 'indicato_dall_atto' richiede l'atto VERIFICATO (esaminato): senza l'atto non si sa cosa chiede")
            if d.get("riferimento_atto") is None:
                errs.append(f"{lab}: 'indicato_dall_atto' richiede riferimento_atto (dove l'atto lo indica)")
        elif d.get("riferimento_atto") is not None:
            errs.append(f"{lab}: riferimento_atto solo per i documenti indicati dall'atto")
        if og == "proposto" and st not in ("PROPOSTA", "NON_APPLICABILE"):
            errs.append(f"{lab}: un documento 'proposto' è solo PROPOSTA (da verificare se l'atto lo chiede)")
        if st == "PROPOSTA" and og != "proposto":
            errs.append(f"{lab}: PROPOSTA richiede origine 'proposto'")
        if d.get("fornito") is True and st in ("DICHIARATO", "MANCANTE", "PROPOSTA"):
            errs.append(f"{lab}: fornito true ma stato {st}: un documento fornito si esamina (VERIFICATO, DA_CONFERMARE o NON_VERIFICABILE)")
        if d.get("fornito") is False and (st == "VERIFICATO" or d.get("examined") is True):
            errs.append(f"{lab}: documento non fornito: non può essere esaminato né VERIFICATO")
        if st == "NON_APPLICABILE" and d.get("fornito") is True:
            errs.append(f"{lab}: NON_APPLICABILE incompatibile con fornito true")
        ri = d.get("responsabile_interno")
        if ri is not None and ri not in ruolo_ids:
            errs.append(f"{lab}: responsabile_interno '{ri}' non è l'id di un ruolo interno")
    doc_ids = _check_unique_ids(docs, "documenti", errs)

    # --- scadenze: lette dall'atto o dichiarate, mai calcolate ---
    for i, s in enumerate(scheda["scadenze"], 1):
        lab = f"scadenza {i}"
        if not _keys(s, SCAD_KEYS, lab, errs):
            continue
        if is_placeholder(s.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta")
        og = s.get("origine")
        if og not in ORIGINI_ATTO:
            errs.append(f"{lab}: origine '{og}' non ammessa (ammesse: atto, dichiarato_utente)")
        for k in ("termine_testo", "riferimento_atto"):
            _opt_text(s.get(k), f"{lab}: {k}", errs)
        _opt_date(s.get("data_scadenza"), f"{lab}: data_scadenza", errs)
        has_val = s.get("termine_testo") is not None or s.get("data_scadenza") is not None
        meta = dict(s, examined=False, source_ref=None, data_fonte=None)
        check_meta(meta, lab, errs, {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE",
                                     "CONFLITTO_FONTI", "NON_APPLICABILE"}, has_val, has_examined=False)
        st = s.get("status")
        if st == "NON_APPLICABILE" and has_val:
            errs.append(f"{lab}: NON_APPLICABILE richiede termine e data null")
        if st not in ("VERIFICATO", "DICHIARATO", "DA_CONFERMARE") and has_val:
            errs.append(f"{lab}: un termine o una data richiede VERIFICATO (letto dall'atto esaminato) o DICHIARATO; mai calcolato o ipotizzato")
        if st == "VERIFICATO":
            if og != "atto" or not atto_verified:
                errs.append(f"{lab}: VERIFICATO richiede origine 'atto' e atto_ricevuto VERIFICATO (esaminato)")
            if s.get("riferimento_atto") is None:
                errs.append(f"{lab}: VERIFICATO richiede riferimento_atto (dove l'atto indica il termine)")
        if st == "DICHIARATO" and og != "dichiarato_utente":
            errs.append(f"{lab}: DICHIARATO richiede origine 'dichiarato_utente'")
        if st == "NON_APPLICABILE" and (og != "atto" or not atto_verified or s.get("riferimento_atto") is None):
            errs.append(f"{lab}: NON_APPLICABILE (l'atto non fissa un termine) richiede atto VERIFICATO e riferimento_atto")
        if st == "DA_CONFERMARE" and has_val and og == "atto" and not atto_verified:
            errs.append(f"{lab}: origine 'atto' richiede l'atto VERIFICATO; con l'atto non esaminato la fonte è dichiarato_utente")
        ds = parse_date(s.get("data_scadenza"))
        if ds and d_atto and ds < d_atto:
            errs.append(f"{lab}: data_scadenza precedente a data_atto")
    scad_ids = _check_unique_ids(scheda["scadenze"], "scadenze", errs)

    # --- canali ---
    for i, c in enumerate(scheda["canali"], 1):
        lab = f"canale {i}"
        if not _keys(c, CANALE_KEYS, lab, errs):
            continue
        if is_placeholder(c.get("canale")):
            errs.append(f"{lab}: canale reale richiesto (nome del canale come indicato)")
        if c.get("uso") not in USI_CANALE:
            errs.append(f"{lab}: uso '{c.get('uso')}' non ammesso (ammessi: {', '.join(sorted(USI_CANALE))})")
        og = c.get("origine")
        if og not in ORIGINI_ATTO:
            errs.append(f"{lab}: origine '{og}' non ammessa (ammesse: atto, dichiarato_utente)")
        _opt_text(c.get("riferimento_atto"), f"{lab}: riferimento_atto", errs)
        meta = dict(c, examined=False, source_ref=None, data_fonte=None, fonti=[])
        check_meta(meta, lab, errs, {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "PROPOSTA"},
                   True, value_needs_value=False, has_examined=False)
        st = c.get("status")
        if st == "VERIFICATO" and (og != "atto" or not atto_verified or c.get("riferimento_atto") is None):
            errs.append(f"{lab}: VERIFICATO richiede origine 'atto', atto VERIFICATO e riferimento_atto")
        if st == "DICHIARATO" and og != "dichiarato_utente":
            errs.append(f"{lab}: DICHIARATO richiede origine 'dichiarato_utente'")
        if st == "PROPOSTA" and c.get("uso") != "comunicazione_interna":
            errs.append(f"{lab}: la skill propone solo canali di comunicazione_interna; i canali verso l'autorità li indica l'atto")
    chan_ids = _check_unique_ids(scheda["canali"], "canali", errs)

    # --- domande ---
    qs = scheda["questions"]
    if len(qs) > MAX_QUESTIONS:
        errs.append(f"questions: massimo {MAX_QUESTIONS} domande per volta (trovate {len(qs)})")
    targets = {"giurisdizione_italiana": giur.get("status"), "ruolo": ruolo.get("status"),
               "atto_ricevuto": a_st}
    for coll, ids in (("documenti", docs), ("scadenze", scheda["scadenze"]), ("ruoli_interni", ruoli_int),
                      ("canali", scheda["canali"])):
        for it in ids:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    # Richieste di documenti: un documento citato e non fornito (DICHIARATO o MANCANTE) si può chiedere di incollarlo.
    for d in docs:
        if isinstance(d, dict) and isinstance(d.get("id"), str) and d.get("fornito") is False and d.get("status") in ("DICHIARATO", "MANCANTE"):
            targets[d["id"]] = REQUEST
    resolved, qids, requests, essential_at = set(), set(), [], []
    for i, q in enumerate(qs, 1):
        lab = f"domanda {i}"
        if not _keys(q, QUESTION_KEYS, lab, errs):
            continue
        if is_placeholder(q.get("id")) or q.get("id") in qids:
            errs.append(f"{lab}: id reale e univoco richiesto")
        qids.add(q.get("id"))
        if is_placeholder(q.get("text")) or len(q["text"].strip()) < 10:
            errs.append(f"{lab}: testo reale richiesto")
        elif q["text"].count("?") != 1:
            errs.append(f"{lab}: una domanda per voce: esattamente un punto interrogativo (un solo dato)")
        res = q.get("resolves")
        if res in ESSENTIAL_KEYS and targets.get(res) in ASKABLE:
            essential_at.append(i)
        if res not in targets:
            errs.append(f"{lab}: resolves deve essere l'id di un dato della scheda (giurisdizione_italiana, ruolo, atto_ricevuto o l'id di una voce)")
        elif targets[res] == REQUEST:
            requests.append(i)
            if res in resolved:
                errs.append(f"{lab}: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
        elif targets[res] not in ASKABLE:
            errs.append(f"{lab}: resolves '{res}' ha stato {targets[res]}: la domanda deve riguardare un dato MANCANTE, DA_CONFERMARE, "
                        "NON_VERIFICABILE o CONFLITTO_FONTI (per esempio quale copia dell'atto fa fede) oppure un documento citato e non fornito")
        elif res in resolved:
            errs.append(f"{lab}: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
        resolved.add(res)
    if requests and essential_at and min(requests) < max(essential_at):
        errs.append("questions: priorità ai dati essenziali: le richieste di documenti vengono dopo le domande sui dati essenziali aperti")
    for key, st in (("giurisdizione_italiana", gs), ("ruolo", ruolo.get("status")), ("atto_ricevuto", a_st)):
        if st in OPEN and key not in resolved and gs != "NON_APPLICABILE":
            errs.append(f"{key}: dato essenziale {st} ma nessuna domanda lo risolve")

    # --- rinvii, non coperto, rifiuti ---
    for i, r in enumerate(scheda["rinvii"], 1):
        if _keys(r, {"skill", "motivo"}, f"rinvio {i}", errs):
            if r.get("skill") == SELF:
                errs.append(f"rinvio {i}: una skill non rinvia a se stessa")
            elif r.get("skill") == ORCHESTRATOR:
                errs.append(f"rinvio {i}: la scheda non rinvia all'orchestratore")
            elif r.get("skill") not in skills:
                errs.append(f"rinvio {i}: la skill '{r.get('skill')}' non esiste nel repo")
            if is_placeholder(r.get("motivo")) or len(r["motivo"].strip()) < 15:
                errs.append(f"rinvio {i}: motivo reale (almeno 15 caratteri) richiesto")
            elif LINK_RE.search(r["motivo"]):
                errs.append(f"rinvio {i}: il rinvio è solo testo, niente link o percorsi")
    for i, nc in enumerate(scheda["not_covered"], 1):
        if _keys(nc, {"topic", "reason"}, f"not_covered {i}", errs):
            for f in ("topic", "reason"):
                if is_placeholder(nc.get(f)):
                    errs.append(f"not_covered {i}: {f} reale richiesto")
    for i, rf in enumerate(scheda["refused"], 1):
        if _keys(rf, {"request", "reason"}, f"refused {i}", errs):
            for f in ("request", "reason"):
                if is_placeholder(rf.get(f)):
                    errs.append(f"refused {i}: {f} reale richiesto")

    # --- coerenza dell'esito ---
    if outcome in OUTCOMES:
        errs.extend(_check_outcome(scheda, outcome, giur, ruolo, atto, atto_verified, docs, ruoli_int))
    return errs


def completo_blockers(scheda, giur, ruolo, atto, atto_verified, docs, ruoli_int):
    """Motivi per cui la scheda NON può essere COMPLETO (vuoto = COMPLETO ammesso)."""
    b = []
    if giur.get("status") not in ("VERIFICATO", "DICHIARATO"):
        b.append("giurisdizione italiana non dichiarata o verificata")
    if ruolo.get("status") not in ("VERIFICATO", "DICHIARATO"):
        b.append("ruolo non noto")
    if not atto_verified or atto.get("data_atto") is None:
        b.append("atto non esaminato (VERIFICATO) o senza data")
    if not docs or any(d.get("status") not in ("VERIFICATO", "NON_APPLICABILE", "PROPOSTA") for d in docs
                       if isinstance(d, dict)) or not any(
            d.get("status") == "VERIFICATO" for d in docs if isinstance(d, dict)):
        b.append("documenti assenti, non esaminati o mancanti")
    sc = scheda["scadenze"]
    if not sc or any(s.get("status") not in ("VERIFICATO", "NON_APPLICABILE") for s in sc if isinstance(s, dict)):
        b.append("scadenze assenti o non lette dall'atto esaminato")
    if not ruoli_int or any(r.get("status") in ("MANCANTE", "DA_CONFERMARE") for r in ruoli_int if isinstance(r, dict)) \
            or not any(r.get("status") in ("DICHIARATO", "DECISIONE_APPROVATA") for r in ruoli_int if isinstance(r, dict)):
        b.append("ruoli interni assenti, mancanti o non dichiarati")
    ch = scheda["canali"]
    if not ch or any(c.get("status") not in ("VERIFICATO", "DICHIARATO", "PROPOSTA") for c in ch if isinstance(c, dict)):
        b.append("canali assenti o non noti")
    if scheda["questions"]:
        b.append("domande aperte")
    if scheda["refused"] or scheda["not_covered"]:
        b.append("richieste rifiutate o temi non coperti")
    return b


def _check_outcome(scheda, outcome, giur, ruolo, atto, atto_verified, docs, ruoli_int):
    errs = []
    gs, gv, a_st, tv = giur.get("status"), giur.get("value"), atto.get("status"), atto.get("tipo")
    if gs == "NON_APPLICABILE":
        # giurisdizione dichiarata non italiana: la skill non si applica
        if outcome != "PARZIALE":
            errs.append("giurisdizione non italiana (NON_APPLICABILE): l'esito è PARZIALE con motivo, nessuna scheda operativa")
        for k in ("documenti", "scadenze", "ruoli_interni", "canali", "questions"):
            if scheda[k]:
                errs.append(f"giurisdizione non italiana: {k} deve essere vuoto (la skill non si applica)")
        return errs
    if gv is None:
        required = "BLOCCATO_DA_DATI"
        why = "giurisdizione non dichiarata: perimetro ignoto"
    elif a_st in ("CONFLITTO_FONTI", "NON_VERIFICABILE"):
        required = "BLOCCATO_DA_FONTI"
        why = f"atto ricevuto {a_st}: fonte essenziale in conflitto o non verificabile"
    elif tv is None:
        required = "BLOCCATO_DA_DATI"
        why = "tipo di atto ignoto: soggetto ignoto"
    else:
        required = None
    if required:
        if outcome != required:
            errs.append(f"outcome {outcome} incompatibile: {why} (esito richiesto: {required})")
        if scheda["scadenze"]:
            errs.append("esito bloccato: scadenze deve essere vuoto (nessun termine si legge senza perimetro e atto affidabile)")
        if required == "BLOCCATO_DA_DATI" and not scheda["questions"]:
            errs.append("outcome BLOCCATO_DA_DATI richiede almeno una domanda")
        return errs
    if outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
        errs.append(f"outcome {outcome} senza motivo nei dati: perimetro (giurisdizione, tipo di atto) noto e atto non in conflitto: usare PARZIALE o COMPLETO")
        return errs
    blockers = completo_blockers(scheda, giur, ruolo, atto, atto_verified, docs, ruoli_int)
    if outcome == "COMPLETO" and blockers:
        errs.append("outcome COMPLETO incompatibile: " + "; ".join(blockers))
    if outcome == "PARZIALE" and not blockers:
        errs.append("nessun dato mancante, non esaminato o rifiutato: l'esito è COMPLETO")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_garante_proceedings.py scheda.json")
        return 2
    try:
        scheda = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
        errs = validate(scheda)
    except (OSError, ValueError) as e:
        print(f"ERRORE lettura: {e}")
        return 2
    for e in errs:
        print("ERRORE", e)
    print(f"FAIL ({len(errs)} errori)" if errs else "PASS")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
