#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-breach (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_breach.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), cronologia in ordine
con giorni relativi e incerti MAI convertiti in data (restano nelle parole dell'utente), categorie di
dati e di interessati solo dichiarate o lette (cifre solo nel campo numerico), misure solo dichiarate o
lette, comunicazioni con `effettuata` dichiarata o letta, termini SOLO letti da una fonte esaminata
(VERIFICATO) o dichiarati dall'utente come letti in un documento che nomina (mai ricordati a memoria,
mai calcolati: la scheda non ha campi di scadenza), rinvio testuale a cybersecurity-skills/
nis2-incident-notification se l'utente dichiara la sovrapposizione, esito determinato dalle regole,
assenza di qualificazioni di gravità o rischio, di conclusioni sull'obbligo di notifica, di norme,
importi e termini a memoria e di dati personali di persone fisiche. NON valuta la violazione, NON dice
se o quando notificare e NON verifica che fonti, termini o fatti esistano o dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-breach"
ORCHESTRATOR = "gdpr-orchestrator"
NIS2_SKILL = "cybersecurity-skills/nis2-incident-notification"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "istruzioni_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento", "istruzioni_autorita")
EVENTI = {"inizio", "rilevamento", "valutazione", "contenimento", "ripristino", "altro"}
COM_CATEGORIE = {"autorita_controllo", "interessati", "titolare", "responsabile", "altri_soggetti"}
EVID_CATEGORIE = {"registro_eventi", "comunicazioni", "valutazioni", "decisioni", "rapporti_tecnici", "registro_violazioni", "altro"}
RUOLI = {"titolare", "responsabile"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "ruolo",
            "dati_personali_coinvolti", "sovrapposizione_nis2_dichiarata", "cronologia", "categorie_dati",
            "categorie_interessati", "misure", "comunicazioni", "termini", "evidenze", "fonti_da_consultare",
            "questions", "rinvii", "not_covered", "refused"}
LISTS = ("cronologia", "categorie_dati", "categorie_interessati", "misure", "comunicazioni", "termini", "evidenze",
         "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = LISTS[:9]
CRON_KEYS = {"id", "evento", "descrizione", "data_ora", "quando_dichiarato"} | vc.META
KNOWN_ITEM = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
CAT_KEYS = {"id", "descrizione"} | vc.META
INT_KEYS = CAT_KEYS | {"numero_dichiarato"}
MIS_KEYS = {"id", "descrizione", "data_ora"} | vc.META
COM_KEYS = {"id", "categoria", "descrizione", "effettuata", "data_ora"} | vc.META
COM_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}
DERIVED = {"origine", "fonte_id", "riferimento_fonte", "status", "note"}
TERM_KEYS = {"id", "comunicazione_id", "descrizione", "termine_testo", "decorrenza_testo"} | DERIVED
TERM_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}

# Qualificazioni, rischio e obbligo di notifica: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("gravit", "severit", "rischio", "notificabil", "notifica_dovuta", "tempestiv", "ritardo",
                   "scadenza", "data_limite", "scade", "qualificaz", "esito_notifica")
EXTRA_ASSERTIVE = [
    r"\b(non\s+)?comporta\w*\s+(un\s+|alcun\s+)?rischi\w+",
    r"\brischi\w*\s+(è|risulta|sarebbe|appare)\s+(elevat\w+|alto|alta|basso|bassa|probabile|improbabile|presente|assente)\b",
    r"\brischio\s+(elevato|alto|basso)\b",
    r"\b(è|risulta|appare|sarebbe)\s+(una\s+)?(violazione\s+)?(grave|lieve|critica|seria)\b",
    r"\b(violazione|incidente)\s+(è\s+)?(grave|lieve|critic\w+|seri\w+)\b",
    r"\bnotifica\w*\s+(è\s+|risulta\s+)?(obbligatori\w+|dovuta|non dovuta|necessaria|non necessaria)\b",
    r"\bcomunicazion\w+\s+(agli\s+interessati\s+)?(è\s+|risulta\s+)?(obbligatori\w+|dovuta|non dovuta|necessaria|non necessaria)\b",
    r"\b(è|risulta|sarebbe)\s+(non\s+)?(obbligatori\w+|dovut\w+)\b",
    r"\bnon\s+(è\s+)?(necessario|obbligatorio)\s+(notificare|comunicare)\b",
    r"\b(deve|devono|dovete|va)\s+(essere\s+)?(notificat\w+|comunicat\w+)\b|\bda\s+notificare\s+(entro|subito|immediatamente)",
    r"\b(scade|scadr[àa]|scaduto|scadono)\b|\bscadenza\s+(è|sarà|il|al|del)\b",
    r"\bentro\s+(il|le|l'|i)\s*\d",
    r"\b(in\s+ritardo|fuori\s+termine|nei\s+termini|entro\s+i\s+termini|tempestiv\w+)\b",
]
EXTRA_WORDS = [r"\befficac\w+", r"\binefficac\w+"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def _cat_items(items, name, errs, with_number=False):
    keys = INT_KEYS if with_number else CAT_KEYS
    for i, c in enumerate(items, 1):
        lab = f"{name} {i}"
        if not vc.keys_exact(c, keys, lab, errs):
            continue
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (categoria dichiarata, non dati reali)")
        vc.check_meta(c, lab, errs, KNOWN_ITEM, True, value_needs_value=False)
        vc.no_digits(c.get("descrizione"), f"{lab}: descrizione", errs)
        vc.no_digits(c.get("note"), f"{lab}: note", errs)
        if with_number:
            n = c.get("numero_dichiarato")
            if n is not None:
                if isinstance(n, bool) or not isinstance(n, int) or n < 1:
                    errs.append(f"{lab}: numero_dichiarato deve essere un intero positivo o null (mai 0 inventato)")
                elif c.get("status") not in vc.KNOWN:
                    errs.append(f"{lab}: numero_dichiarato solo con VERIFICATO o DICHIARATO (come dichiarato o letto; mai stimato)")
    return vc.unique_ids(items, name, errs)


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = (repo_skills() if skills is None else set(skills)) | {NIS2_SKILL}

    # --- fatti dichiarati ---
    facts = {}
    for k, kw in (("stato_membro", {}), ("ruolo", {"enum": RUOLI}),
                  ("dati_personali_coinvolti", {"boolean": True}), ("sovrapposizione_nis2_dichiarata", {"boolean": True})):
        facts[k] = doc[k]
        if not vc.check_fact(doc[k], k, errs, vc.FACT_STATUSES, **kw):
            return errs
    rv = facts["ruolo"]
    if rv.get("status") == "DA_CONFERMARE" and rv.get("value") is not None:
        errs.append("ruolo: DA_CONFERMARE richiede value null (contitolarità o ruolo incerto: null e rinvio a gdpr-scope-roles)")

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- comunicazioni ---
    for i, c in enumerate(doc["comunicazioni"], 1):
        lab = f"comunicazione {i}"
        if not vc.keys_exact(c, COM_KEYS, lab, errs):
            continue
        if c.get("categoria") not in COM_CATEGORIE:
            errs.append(f"{lab}: categoria '{c.get('categoria')}' non ammessa (ammesse: {', '.join(sorted(COM_CATEGORIE))})")
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (categoria di destinatario come indicata dalla fonte o dall'utente)")
        vc.opt_date(c.get("data_ora"), f"{lab}: data_ora", errs, partial=True)
        eff, st = c.get("effettuata"), c.get("status")
        if eff is not None and not isinstance(eff, bool):
            errs.append(f"{lab}: effettuata deve essere true, false o null")
        vc.check_meta(c, lab, errs, COM_STATUSES, eff is not None)
        if st == "PROPOSTA" and (eff is not None or c.get("data_ora") is not None):
            errs.append(f"{lab}: PROPOSTA (voce di lavoro neutra, da riscontrare nelle fonti) richiede effettuata e data_ora null")
        if st in ("NON_APPLICABILE", "DA_CONFERMARE", "MANCANTE") and (eff is not None or c.get("data_ora") is not None):
            errs.append(f"{lab}: {st} richiede effettuata e data_ora null")
        if st == "VERIFICATO" and eff is not True:
            errs.append(f"{lab}: VERIFICATO richiede effettuata true (comunicazione risultante dal documento esaminato)")
        if c.get("data_ora") is not None and eff is not True:
            errs.append(f"{lab}: data_ora solo per una comunicazione effettuata")
        vc.check_when(f"{c.get('descrizione') or ''} {c.get('note') or ''}", c.get("data_ora"), st, lab, errs)
    com_ids = vc.unique_ids(doc["comunicazioni"], "comunicazioni", errs)

    # --- cronologia ---
    previous = None
    for i, c in enumerate(doc["cronologia"], 1):
        lab = f"evento {i}"
        if not vc.keys_exact(c, CRON_KEYS, lab, errs):
            continue
        if c.get("evento") not in EVENTI:
            errs.append(f"{lab}: evento '{c.get('evento')}' non ammesso (ammessi: {', '.join(sorted(EVENTI))})")
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa è accaduto)")
        vc.opt_date(c.get("data_ora"), f"{lab}: data_ora", errs, partial=True)
        vc.opt_text(c.get("quando_dichiarato"), f"{lab}: quando_dichiarato", errs)
        st, d, q = c.get("status"), c.get("data_ora"), c.get("quando_dichiarato")
        hv = (d is not None or q is not None) if st == "DICHIARATO" or st not in ("VERIFICATO", "DA_CONFERMARE") else d is not None
        vc.check_meta(c, lab, errs, vc.FACT_STATUSES, hv,
                      null_hint=" (giorno relativo o incerto: data_ora null, le parole dell'utente stanno in quando_dichiarato)")
        if st == "VERIFICATO" and q is not None:
            errs.append(f"{lab}: quando_dichiarato solo per eventi riferiti dall'utente (un evento VERIFICATO ha data_ora dal documento)")
        if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") and q is not None:
            errs.append(f"{lab}: {st} richiede quando_dichiarato null")
        vc.check_when(f"{q or ''} {c.get('descrizione') or ''} {c.get('note') or ''}", d, st, lab, errs)
        ok, when = vc.parse_when(d, partial=True)
        if ok and when is not None:
            cur = (when, "T" in d)
            if previous is not None:
                exact = cur[1] and previous[1]
                if (when < previous[0]) if exact else (when.date() < previous[0].date()):
                    errs.append(f"{lab}: la cronologia deve essere in ordine (evento precedente a quello che lo precede)")
            if previous is None or when >= previous[0]:
                previous = cur
    vc.unique_ids(doc["cronologia"], "cronologia", errs)

    # --- categorie di dati e di interessati, misure ---
    _cat_items(doc["categorie_dati"], "categoria di dati", errs)
    _cat_items(doc["categorie_interessati"], "categoria di interessati", errs, with_number=True)
    for i, m in enumerate(doc["misure"], 1):
        lab = f"misura {i}"
        if not vc.keys_exact(m, MIS_KEYS, lab, errs):
            continue
        if vc.is_placeholder(m.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (misura adottata, come dichiarata o letta)")
        vc.opt_date(m.get("data_ora"), f"{lab}: data_ora", errs, partial=True)
        vc.check_meta(m, lab, errs, KNOWN_ITEM, True, value_needs_value=False)
        if m.get("data_ora") is not None and m.get("status") not in vc.KNOWN:
            errs.append(f"{lab}: data_ora solo con VERIFICATO o DICHIARATO")
        vc.check_when(f"{m.get('descrizione') or ''} {m.get('note') or ''}", m.get("data_ora"), m.get("status"), lab, errs)
    vc.unique_ids(doc["misure"], "misure", errs)

    # --- termini: solo letti o dichiarati, mai calcolati ---
    for i, t in enumerate(doc["termini"], 1):
        lab = f"termine {i}"
        if not vc.keys_exact(t, TERM_KEYS, lab, errs):
            continue
        if vc.is_placeholder(t.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta")
        if t.get("comunicazione_id") is not None and t["comunicazione_id"] not in com_ids:
            errs.append(f"{lab}: comunicazione_id '{t['comunicazione_id']}' non è l'id di una comunicazione")
        for k in ("termine_testo", "decorrenza_testo"):
            vc.opt_text(t.get(k), f"{lab}: {k}", errs)
        vc.check_derived(t, lab, errs, by_id, TERM_STATUSES, {"fonte", "dichiarato_utente"})
        vc.check_declared_read(t, lab, errs)
        st, has = t.get("status"), t.get("termine_testo") is not None
        if st in ("VERIFICATO", "DICHIARATO") and not has:
            errs.append(f"{lab}: {st} richiede termine_testo (come letto nella fonte o come dichiarato)")
        if st not in ("VERIFICATO", "DICHIARATO") and (has or t.get("decorrenza_testo") is not None):
            errs.append(f"{lab}: termine e decorrenza solo con VERIFICATO (letti da una fonte esaminata) o DICHIARATO; mai calcolati o ricordati a memoria")
        if st == "NON_APPLICABILE" and t.get("origine") != "dichiarato_utente":
            errs.append(f"{lab}: NON_APPLICABILE richiede origine 'dichiarato_utente' con nota")
    vc.unique_ids(doc["termini"], "termini", errs)

    vc.check_evidenze(doc["evidenze"], EVID_CATEGORIE, errs)

    # --- domande, rinvii ---
    cr = [c for c in doc["cronologia"] if isinstance(c, dict)]
    ril_known = any(c.get("evento") == "rilevamento" and c.get("status") in vc.KNOWN for c in cr)
    ril_conflict = not ril_known and any(c.get("evento") == "rilevamento" and c.get("status") == "CONFLITTO_FONTI" for c in cr)
    targets = {k: facts[k].get("status") for k in facts}
    targets["cronologia"] = "DICHIARATO" if ril_known else "CONFLITTO_FONTI" if ril_conflict else "MANCANTE"
    for coll in ("cronologia", "categorie_dati", "categorie_interessati", "misure", "comunicazioni", "termini",
                 "evidenze", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    st = {k: facts[k].get("status") for k in facts}
    # Dati essenziali (prova cieca 2026-12-12): ciò che l'utente racconta li dichiara.
    if st["dati_personali_coinvolti"] == "MANCANTE" and any(
            isinstance(c, dict) and c.get("status") in vc.KNOWN for c in doc["categorie_dati"] + doc["categorie_interessati"]):
        errs.append("dati_personali_coinvolti: categorie di dati o di interessati dichiarate o lette: il coinvolgimento di dati personali "
                    "è dichiarato (DICHIARATO con nota), non MANCANTE")
    if cr and not any(c.get("evento") == "rilevamento" for c in cr) and any(c.get("status") == "DICHIARATO" for c in cr):
        errs.append("cronologia: l'utente racconta fatti della violazione ma manca l'evento di rilevamento: il racconto di un fatto già "
                    "noto è un rilevamento implicito DICHIARATO (data_ora null se l'utente non dice quando se n'è accorto)")
    dp = facts["dati_personali_coinvolti"]
    na_data = st["dati_personali_coinvolti"] in vc.KNOWN and dp.get("value") is False
    aliases = {c["id"]: "cronologia" for c in cr if c.get("evento") == "rilevamento" and isinstance(c.get("id"), str)}
    vc.check_questions(doc["questions"], targets,
                       [] if na_data else ["stato_membro", "cronologia", "dati_personali_coinvolti", "ruolo"], errs, aliases=aliases, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"comunicazione {i}: descrizione", c.get("descrizione")) for i, c in enumerate(doc["comunicazioni"], 1) if isinstance(c, dict)],
                         errs)
    if facts["sovrapposizione_nis2_dichiarata"].get("value") is True and not na_data and not any(
            isinstance(r, dict) and r.get("skill") == NIS2_SKILL for r in doc["rinvii"]):
        errs.append(f"rinvii: l'utente dichiara la sovrapposizione con la notifica NIS2: serve il rinvio testuale a {NIS2_SKILL}")
    if st["ruolo"] == "DA_CONFERMARE" and not any(isinstance(r, dict) and r.get("skill") == "gdpr-scope-roles" for r in doc["rinvii"]):
        errs.append("rinvii: ruolo DA_CONFERMARE (contitolarità o ruolo incerto): serve il rinvio testuale a gdpr-scope-roles")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "dati personali dichiarati non coinvolti: la skill non si applica (nessun dato personale dichiarato)" if na_data else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale e quale autorità consultare"
    elif st["dati_personali_coinvolti"] in unknown:
        blocked_data = "coinvolgimento di dati personali non noto: soggetto della violazione ignoto"
    elif not ril_known and not ril_conflict:
        blocked_data = "nessun evento di rilevamento dichiarato o verificato: fatto della violazione ignoto"
    stuck_what = [k for k in ("stato_membro", "dati_personali_coinvolti") if st[k] in stuck] + \
                 (["cronologia (rilevamento)"] if ril_conflict else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    L = lambda k: [x for x in doc[k] if isinstance(x, dict)]
    blockers = []
    if any(st[k] not in vc.KNOWN for k in st):
        blockers.append("Stato membro, ruolo, dati personali o sovrapposizione NIS2 non noti")
    if any(c.get("status") not in vc.KNOWN for c in cr):
        blockers.append("eventi della cronologia mancanti, da confermare o in conflitto")
    for k, what in (("categorie_dati", "categorie di dati"), ("categorie_interessati", "categorie di interessati"), ("misure", "misure")):
        if not any(x.get("status") in vc.KNOWN for x in L(k)) or any(x.get("status") not in vc.KNOWN for x in L(k)):
            blockers.append(f"{what} assenti o da confermare")
    cs = L("comunicazioni")
    if not cs or any(c.get("status") not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE") for c in cs):
        blockers.append("comunicazioni assenti, proposte o ancora aperte")
    ts = L("termini")
    if not any(t.get("status") in vc.KNOWN for t in ts) or any(t.get("status") in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE") for t in ts):
        blockers.append("termini non letti dalle fonti o ancora aperti")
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
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_breach.py", validate))
