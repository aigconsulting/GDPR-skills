#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-cookies-marketing (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_cookies_marketing.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), inventario di
tecnologie (cookie, identificatori locali, pixel, SDK) e di attività di marketing con tipo, finalità e
categoria SOLO dichiarati o letti (mai deciso dalla skill), riscontri di informativa e consenso sui soli
documenti forniti secondo la copertura (integrale, estratto, solo indice) e rimandi a documenti esistenti,
VERIFICATO solo se coperto da un documento esaminato, lacune coerenti con gli stati e con i riscontri,
fonti da consultare per CATEGORIA, esito determinato dalle regole, assenza di giudizi di conformità, di
classificazioni «tecnico/non tecnico» decise dalla skill, di giudizi sul consenso, di nomi di prodotto,
di norme, importi e termini a memoria e di dati personali di persone fisiche. Con Stato membro non
dichiarato come Italia le fonti restano per categoria, senza nominare fonti o autorità italiane. NON
valuta se il consenso o l'informativa siano validi e NON verifica che i documenti esistano o dicano
quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-cookies-marketing"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "disciplina_comunicazioni_elettroniche", "normativa_nazionale", "linee_guida_comitato",
             "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento", "disciplina_comunicazioni_elettroniche")
TIPI = {"cookie", "identificatore_locale", "pixel", "sdk", "altro_dichiarato"}
CATEGORIE_DICH = {"tecnico_dichiarato", "analitico_dichiarato", "profilazione_dichiarato", "marketing_dichiarato", "altro_dichiarato"}
CANALI = {"email", "sms", "telefono", "posta", "messaggistica", "social", "altro_dichiarato"}
DOC_CATEGORIE = {"cookie_policy", "testo_banner", "informativa_marketing", "elenco_tecnologie", "registro_consensi", "altro"}
EL_TEC = ("tipo", "finalita", "categoria_dichiarata", "informativa", "consenso")
EL_ATT = ("canale", "finalita", "informativa", "consenso")
RISCONTRI = ("informativa", "consenso")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "tecnologie", "attivita_marketing",
            "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("tecnologie", "attivita_marketing", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = LISTS[:4] + ("questions",)
TEC_KEYS = {"id", "nome", "tipo", "finalita", "categoria_dichiarata", "informativa", "consenso", "lacune"}
ATT_KEYS = {"id", "nome", "canale", "finalita", "informativa", "consenso", "lacune"}
RISC_KEYS = {"presente", "documento_id"} | vc.META
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}
OPEN_EL = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}

PRODUCTS = (r"google analytics|google tag manager|facebook pixel|meta pixel|hotjar|mailchimp|hubspot|matomo|cookiebot|iubenda|"
            r"onetrust|didomi|trustarc|doubleclick|criteo|taboola|outbrain|sendinblue|brevo|klaviyo|salesforce|tiktok pixel|linkedin insight")
# Conformità, classificazione tecnico/non tecnico, giudizi sul consenso, prodotti: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("esenz", "valid", "cmp", "banner_conform", "necessar", "liceit")
EXTRA_EXACT = {"tecnico", "non_tecnico", "cookie_tecnico", "prodotto_consigliato", "strumento_consigliato"}
_TECH = r"(cookie|tracker|pixel|sdk|identificator\w+|tecnologi\w+|trattament\w+)"
EXTRA_ASSERTIVE = [
    rf"\b(il|lo|la|i|gli|le)?\s*{_TECH}\s+(è|sono|risulta|risultano|va|vanno|sarebbe|sarebbero)\s+(un\s+|dei\s+)?(cookie\s+)?"
    r"(non\s+)?(tecnic\w+|analitic\w+|di profilazione|esent\w+|necessari\w+|essenzial\w+|strettamente)",
    r"\b(non\s+)?(richiede|richiedono|serve|servono|necessita|necessitano|occorre|bisogna acquisire|va acquisito)\s+(il\s+|alcun\s+|un\s+)?consens\w+",
    r"\b(esente|esenti|esentat\w+|esclus\w+|escluso)\s+(dal|da)\s+(consens\w+|obbligo)",
    r"\bconsens\w+\s+(è|sono|risulta|risultano|appare|sarebbe)\s+(non\s+)?(valid\w+|invalid\w+|libero|libera|liberi|specific\w+|informat\w+|granulare|dovut\w+|necessari\w+|richiest\w+|lecit\w+|acquisit\w+ correttamente)",
    r"\b(il\s+|l')?(banner|informativa|cookie policy|testo|modulo|meccanismo)\s+(è|risulta|appare|sarebbe)\s+(non\s+)?(corrett\w+|valid\w+|invalid\w+|complet\w+|incomplet\w+|chiar\w+|trasparent\w+|a norma|lecit\w+|illecit\w+|efficac\w+)",
    r"\b(il\s+)?(tracciamento|marketing|l'invio|la profilazione)\s+(è|risulta|sarebbe)\s+(non\s+)?(lecit\w+|illecit\w+|legittim\w+|ammess\w+|consentit\w+|vietat\w+|permess\w+)",
    r"\b(si può|si possono|potete|puoi|è possibile|non si può|non potete|è vietato|è consentito)\s+(usare|installare|attivare|tracciare|inviare|profilare)\b",
    r"\b(usate|adottate|installate|scegliete|implementate|attivate)\s+(un|una|il|lo|la|l')?\s*(banner|piattaforma|strument\w+|software|prodott\w+|soluzion\w+)\b",
    rf"\b({PRODUCTS})\b",
]
EXTRA_WORDS = [r"\binvalid\w+", r"\bvalid[aeio]\b", r"\bincomplet\w+", r"\billecit\w+", r"\blecit\w+", r"\bcorrett\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def _riscontro(o, lab, errs, docs, item_id):
    """Riscontro sul testo di un documento: `presente` e `documento_id`. Restituisce (stato, presente)."""
    if not vc.keys_exact(o, RISC_KEYS, lab, errs):
        return None, None
    pr, did = o.get("presente"), o.get("documento_id")
    if pr is not None and not isinstance(pr, bool):
        errs.append(f"{lab}: presente deve essere true, false o null (come risulta dal testo o come dichiarato)")
        pr = None
    d = None
    if did is not None:
        d = docs.get(did) if isinstance(did, str) else None
        if d is None:
            errs.append(f"{lab}: documento_id '{did}' non è l'id di un documento della scheda")
    st = o.get("status")
    vc.check_meta(o, lab, errs, vc.RISC_STATUSES, pr is not None, value_needs_value=False)
    if pr is not None and st not in vc.KNOWN:
        errs.append(f"{lab}: presente solo con VERIFICATO o DICHIARATO (altrimenti null)")
    if pr is None and st in vc.KNOWN:
        errs.append(f"{lab}: {st} richiede presente true o false (usare MANCANTE o DA_CONFERMARE se non si sa)")
    if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "DA_CONFERMARE", "NON_APPLICABILE") and pr is not None:
        errs.append(f"{lab}: {st} richiede presente null")
    if st == "MANCANTE" and did is not None:
        errs.append(f"{lab}: MANCANTE richiede documento_id null")
    if st == "VERIFICATO" and d is not None:
        full = d.get("status") == "VERIFICATO" and d.get("examined") is True and d.get("copertura") == "integrale"
        part = d.get("status") == "VERIFICATO" and d.get("examined") is True and d.get("copertura") == "estratto" and pr is True
        if not (full or part):
            errs.append(f"{lab}: VERIFICATO richiede il documento VERIFICATO con testo integrale esaminato (con un estratto solo un elemento trovato "
                        "nell'estratto; con il solo indice o un documento non fornito lo stato massimo è DA_CONFERMARE con nota)")
        elif o.get("data_fonte") != d.get("data_fonte"):
            errs.append(f"{lab}: data_fonte del riscontro diversa da quella del documento (è la data del documento)")
        if item_id not in (d.get("copre") or []):
            errs.append(f"{lab}: il documento '{did}' non copre questa voce (campo copre)")
    if st == "VERIFICATO" and d is None:
        errs.append(f"{lab}: VERIFICATO richiede documento_id di un documento esaminato")
    if st == "DICHIARATO" and d is not None and d.get("fornito") is not False:
        errs.append(f"{lab}: DICHIARATO solo senza documento o con un documento non fornito (fornito false): un documento fornito si esamina")
    return st, pr


def _voce(t, lab, keys, elements, kinds, docs, errs, el_status):
    """Voce dell'inventario. Restituisce (id, stati per elemento, insieme degli elementi attesi come lacuna) o None."""
    if not vc.keys_exact(t, keys, lab, errs):
        return None
    if vc.is_placeholder(t.get("nome")):
        errs.append(f"{lab}: nome reale richiesto (descrizione generica con le parole dell'utente, senza nomi di prodotto)")
    tid = t.get("id")
    st_map, gaps = {}, set()
    for el in elements:
        if el in RISCONTRI:
            s, pr = _riscontro(t[el], f"{lab}, {el}", errs, docs, tid) if isinstance(t[el], dict) else (None, None)
            if s in OPEN_EL or (s in vc.KNOWN and pr is False):
                gaps.add(el)  # presente false: non trovato nel testo esaminato, resta fra le lacune
        else:
            kw = kinds[el]
            s = t[el].get("status") if vc.check_fact(t[el], f"{lab}, {el}", errs, EL_STATUSES, **kw) else None
            if s in OPEN_EL:
                gaps.add(el)
        st_map[el] = s
    if isinstance(tid, str):
        for el, s in st_map.items():
            el_status[f"{tid}.{el}"] = s
    lac = t.get("lacune")
    if not isinstance(lac, list) or any(not isinstance(x, str) for x in lac):
        errs.append(f"{lab}: lacune deve essere un elenco di nomi di elementi")
    else:
        bad = [x for x in lac if x not in elements]
        if bad:
            errs.append(f"{lab}: lacune contiene nomi non ammessi ({', '.join(map(str, bad))}; ammessi: {', '.join(elements)})")
        if len(set(lac)) != len(lac):
            errs.append(f"{lab}: lacune contiene voci duplicate")
        if set(lac) - set(bad) != gaps:
            errs.append(f"{lab}: lacune non coerenti con gli stati: devono elencare esattamente gli elementi MANCANTE, DA_CONFERMARE, "
                        f"NON_VERIFICABILE o CONFLITTO_FONTI e i riscontri con presente false (attese: {', '.join(sorted(gaps)) or 'nessuna'})")
    return tid, st_map, gaps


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
    na_state = st_membro == "NON_APPLICABILE"

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- documenti con copertura (i riscontri li citano per id) ---
    vc.check_evidenze(doc["documenti"], DOC_CATEGORIE, errs, name="documento", extra_keys={"copertura", "copre"})
    vc.check_copertura(doc["documenti"], errs, "documento", estratto_verificato=True)
    vc.unique_ids(doc["documenti"], "documenti", errs)
    docs = {d["id"]: d for d in doc["documenti"] if isinstance(d, dict) and isinstance(d.get("id"), str)}

    # --- inventario ---
    el_status, ver_item, closed_all, risc_ok = {}, {}, True, True
    voci = []
    for coll, keys, elements, kinds, lab0 in (
            ("tecnologie", TEC_KEYS, EL_TEC, {"tipo": {"enum": TIPI}, "finalita": {}, "categoria_dichiarata": {"enum": CATEGORIE_DICH}}, "tecnologia"),
            ("attivita_marketing", ATT_KEYS, EL_ATT, {"canale": {"enum": CANALI}, "finalita": {}}, "attività di marketing")):
        for i, t in enumerate(doc[coll], 1):
            r = _voce(t, f"{lab0} {i}", keys, elements, kinds, docs, errs, el_status)
            if r is None:
                closed_all = False
                continue
            tid, st_map, gaps = r
            voci.append(tid)
            if any(s in OPEN_EL for s in st_map.values()):
                closed_all = False
            if any(s not in ("VERIFICATO", "NON_APPLICABILE") for el, s in st_map.items() if el in RISCONTRI):
                risc_ok = False
            if any(s not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") for el, s in st_map.items() if el not in RISCONTRI):
                closed_all = False
            if isinstance(tid, str):
                ver_item[tid] = "VERIFICATO" if any(s == "VERIFICATO" for s in st_map.values()) else None
    item_ids = vc.unique_ids(doc["tecnologie"] + doc["attivita_marketing"], "tecnologie e attività di marketing", errs)
    cover = vc.check_copre(doc["documenti"], item_ids, errs, "documento")
    vc.check_verified_covered(ver_item, cover, errs, label="voce")

    # --- domande, rinvii ---
    inv_known = bool(voci)
    if not inv_known and any(isinstance(d, dict) for d in doc["documenti"]):
        errs.append("documenti senza alcuna voce dell'inventario: se l'utente parla dei cookie, del banner, del consenso o della cookie "
                    "policy del sito senza elencare le tecnologie si apre una voce generica coperta dai documenti (perimetro noto, PARZIALE)")
    targets = {"stato_membro": st_membro, "inventario": "DICHIARATO" if inv_known else "MANCANTE"}
    for k, s in el_status.items():
        targets.setdefault(k, s)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "inventario"], errs, doc=doc)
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
    elif not inv_known:
        blocked_data = "nessuna tecnologia o attività di marketing dichiarata: perimetro dell'inventario ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if not closed_all:
        blockers.append("lacune nelle voci dell'inventario (elementi mancanti, da confermare, in conflitto o non trovati nel testo)")
    if not risc_ok:
        blockers.append("riscontri su informativa e consenso mancanti, dichiarati, da confermare o in conflitto")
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
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_cookies_marketing.py", validate))
