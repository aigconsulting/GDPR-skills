#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-data-subject-rights (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_data_subject_rights.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, coerenza fra stato ed evidenza (VERIFICATO solo con fonte esaminata e datata, data completa;
DICHIARATO con riferimento; CONFLITTO_FONTI con due fonti documentali distinte), registro delle richieste
con cronologia in ordine (giorni relativi e incerti MAI convertiti in data: restano nelle parole
dell'utente), categoria di diritto, verifica dell'identità ed esito SOLO dichiarati o letti, documenti
con copertura (integrale, estratto, solo indice), termini SOLO letti da una fonte esaminata (VERIFICATO) o
dichiarati dall'utente come letti in un documento che nomina (mai ricordati a memoria, mai calcolati: la
scheda non ha campi di scadenza), fonti da consultare per CATEGORIA, esito determinato dalle regole,
assenza di valutazioni di fondatezza, ammissibilità o ritardo, di conclusioni, norme, importi e termini a
memoria e di dati personali di persone fisiche (nessun identificativo dell'interessato). Con Stato membro
non dichiarato come Italia le fonti restano per categoria, senza nominare fonti o autorità italiane. NON
valuta la richiesta, NON dice se o quando rispondere e NON verifica che fonti, termini o fatti esistano o
dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-data-subject-rights"
ORCHESTRATOR = "gdpr-orchestrator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita"}
ESSENZIALI_FONTI = ("testo_regolamento",)
DIRITTI = {"accesso", "rettifica", "cancellazione", "limitazione", "portabilita", "opposizione", "decisione_automatizzata", "altro_dichiarato"}
ESITI = {"accolta", "parzialmente_accolta", "respinta", "in_lavorazione", "ritirata"}
EVENTI = {"ricezione", "richiesta_integrazioni", "proroga_comunicata", "risposta_inviata", "comunicazione_esito", "altro"}
DOC_CATEGORIE = {"richiesta_ricevuta", "risposta_inviata", "registro_richieste", "procedura_interna", "altro"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "richieste", "termini",
            "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("richieste", "termini", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = LISTS[:5]
RICH_KEYS = {"id", "diritto", "esito", "verifica_identita", "eventi"}
EVENTO_KEYS = {"id", "evento", "descrizione", "data_ora", "quando_dichiarato"} | vc.META
DERIVED = {"origine", "fonte_id", "riferimento_fonte", "status", "note"}
TERM_KEYS = {"id", "richiesta_id", "descrizione", "termine_testo", "decorrenza_testo"} | DERIVED
TERM_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE"}
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}

# Fondatezza, ritardo, scadenze calcolate, identificativi dell'interessato: mai prodotti dalla skill.
EXTRA_KEY_PARTS = ("fondat", "ammissibil", "ritard", "scadenza", "data_limite", "scade", "scadut", "tempestiv", "residu", "accoglibil",
                   "legittim", "nominativ", "cognome", "nome_interessat", "interessato_nome", "richiedente", "identificativ",
                   "codice_fiscale", "email", "telefono", "indirizzo", "documento_identita", "decision")
EXTRA_EXACT = {"nome", "interessato", "persona", "utente"}
EXTRA_ASSERTIVE = [
    r"\b(la\s+)?richiesta\s+(è|risulta|appare|sarebbe)\s+(non\s+)?(fondat\w+|infondat\w+|ammissibil\w+|inammissibil\w+|legittim\w+|illegittim\w+|"
    r"accoglibil\w+|eccessiv\w+|pretestuos\w+|tardiv\w+|manifestamente)",
    r"\b(il\s+)?diritto\s+(è|risulta|sarebbe)\s+(non\s+)?(esercitabil\w+|spettant\w+|riconosciut\w+|applicabil\w+)",
    r"\b(va|vanno|può|possono|potete|potreste|andrebbe)\s+(essere\s+)?(accolt\w+|respint\w+|negat\w+|evas\w+|rifiutat\w+|accordat\w+)",
    r"\b(scade|scadr[àa]|scaduto|scaduta|scadono)\b|\bscadenza\s+(è|sarà|il|al|del)\b",
    r"\bentro\s+(il|le|l'|i)\s*\d",
    r"\b(in\s+ritardo|fuori\s+termine|nei\s+termini|entro\s+i\s+termini|tempestiv\w+)\b",
    r"\btermine\s+(calcolato|stimato|residuo)\b|\b(mancano|restano|rimangono)\s+\w+\s+(giorni|settimane|mesi)\b",
    r"\bdecorre\s+(dal|da)\b",
    r"\b(dovete|dovrete|deve|devono)\s+(rispondere|evadere|accogliere|respingere|negare|accordare|cancellare|fornire)\b",
]
EXTRA_WORDS = [r"\bfondat\w+", r"\binfondat\w+", r"\bammissibil\w+", r"\binammissibil\w+", r"\btardiv\w+", r"\bpretestuos\w+", r"\britard\w+"]


REPLY_RE = re.compile(r"\b(rispost\w*|rispond\w*)\b[^.;]{0,40}\binteressat\w*", re.I)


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

    # --- documenti (copertura) ---
    doc_ids = vc.check_evidenze(doc["documenti"], DOC_CATEGORIE, errs, name="documento", extra_keys={"copertura", "richiesta_id"})
    vc.check_copertura(doc["documenti"], errs, "documento")

    # --- registro delle richieste ---
    t_status, ev_status, rich_ids = {}, {}, set()
    ric_known, ric_conflict, ric_ids_events, ric_missing = False, False, [], False
    all_closed = True
    for i, r in enumerate(doc["richieste"], 1):
        lab = f"richiesta {i}"
        if not vc.keys_exact(r, RICH_KEYS, lab, errs):
            all_closed = False
            continue
        rid = r.get("id")
        if isinstance(rid, str):
            rich_ids.add(rid)
        facts = {}
        for k, kw in (("diritto", {"enum": DIRITTI}), ("esito", {"enum": ESITI}), ("verifica_identita", {"boolean": True})):
            if vc.check_fact(r[k], f"{lab}, {k}", errs, vc.FACT_STATUSES, **kw):
                facts[k] = r[k].get("status")
                if isinstance(rid, str):
                    ev_status[f"{rid}.{k}"] = facts[k]
                if facts[k] not in vc.KNOWN:
                    all_closed = False
        evs = r.get("eventi")
        if not isinstance(evs, list):
            errs.append(f"{lab}: eventi deve essere un elenco")
            all_closed = False
            continue
        previous, n_ric, any_ver = None, 0, any(s == "VERIFICATO" for s in facts.values())
        for j, e in enumerate(evs, 1):
            elab = f"{lab}, evento {j}"
            if not vc.keys_exact(e, EVENTO_KEYS, elab, errs):
                continue
            if e.get("evento") not in EVENTI:
                errs.append(f"{elab}: evento '{e.get('evento')}' non ammesso (ammessi: {', '.join(sorted(EVENTI))})")
            if vc.is_placeholder(e.get("descrizione")):
                errs.append(f"{elab}: descrizione reale richiesta (che cosa è accaduto, senza dati dell'interessato)")
            vc.opt_date(e.get("data_ora"), f"{elab}: data_ora", errs, partial=True)
            vc.opt_text(e.get("quando_dichiarato"), f"{elab}: quando_dichiarato", errs)
            st, d, qd = e.get("status"), e.get("data_ora"), e.get("quando_dichiarato")
            hv = (d is not None or qd is not None) if st == "DICHIARATO" or st not in ("VERIFICATO", "DA_CONFERMARE") else d is not None
            vc.check_meta(e, elab, errs, vc.FACT_STATUSES, hv,
                          null_hint=" (giorno relativo o incerto: data_ora null, le parole dell'utente stanno in quando_dichiarato)")
            if st == "VERIFICATO":
                any_ver = True
                if d is not None and vc.source_date_kind(d) != "full":
                    errs.append(f"{elab}: VERIFICATO richiede la data completa (AAAA-MM-GG, anche con ora) letta nel documento")
                if qd is not None:
                    errs.append(f"{elab}: quando_dichiarato solo per eventi riferiti dall'utente (un evento VERIFICATO ha data_ora dal documento)")
            if st in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") and qd is not None:
                errs.append(f"{elab}: {st} richiede quando_dichiarato null")
            vc.check_when(f"{qd or ''} {e.get('descrizione') or ''} {e.get('note') or ''}", d, st, elab, errs)
            ok, when = vc.parse_when(d, partial=True)
            if ok and when is not None:
                cur = (when, "T" in d)
                if previous is not None:
                    exact = cur[1] and previous[1]
                    if (when < previous[0]) if exact else (when.date() < previous[0].date()):
                        errs.append(f"{elab}: la cronologia deve essere in ordine (evento precedente a quello che lo precede)")
                if previous is None or when >= previous[0]:
                    previous = cur
            if e.get("evento") == "ricezione":
                n_ric += 1
                if isinstance(e.get("id"), str):
                    ric_ids_events.append(e["id"])
                if st in vc.KNOWN:
                    ric_known = True
                elif st == "CONFLITTO_FONTI":
                    ric_conflict = True
            if st not in vc.KNOWN:
                all_closed = False
            if isinstance(e.get("id"), str):
                ev_status[e["id"]] = st
        vc.unique_ids(evs, f"{lab}: eventi", errs)
        if n_ric != 1:
            errs.append(f"{lab}: serve esattamente un evento 'ricezione' (anche MANCANTE, con data_ora null): la data di ricezione è il dato sensibile al tempo")
            ric_missing = True
        if any_ver and not any(isinstance(d, dict) and d.get("status") == "VERIFICATO" and d.get("richiesta_id") in (rid, None) for d in doc["documenti"]):
            errs.append(f"{lab}: un dato VERIFICATO richiede un documento VERIFICATO collegato (richiesta_id di questa richiesta o null)")
    vc.unique_ids(doc["richieste"], "richieste", errs)
    for i, d in enumerate(doc["documenti"], 1):
        if isinstance(d, dict) and d.get("richiesta_id") is not None and d.get("richiesta_id") not in rich_ids:
            errs.append(f"documento {i}: richiesta_id '{d.get('richiesta_id')}' non è l'id di una richiesta")

    # --- termini: solo letti o dichiarati, mai calcolati ---
    t_ok = {}
    for i, t in enumerate(doc["termini"], 1):
        lab = f"termine {i}"
        if not vc.keys_exact(t, TERM_KEYS, lab, errs):
            continue
        if vc.is_placeholder(t.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta")
        if not isinstance(t.get("richiesta_id"), str) or t["richiesta_id"] not in rich_ids:
            errs.append(f"{lab}: richiesta_id '{t.get('richiesta_id')}' non è l'id di una richiesta")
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
        if isinstance(t.get("richiesta_id"), str):
            t_ok.setdefault(t["richiesta_id"], []).append(st)
    vc.unique_ids(doc["termini"], "termini", errs)

    # --- domande, rinvii ---
    rich_known = bool([x for x in doc["richieste"] if isinstance(x, dict)])
    targets = {"stato_membro": st_membro, "richieste": "DICHIARATO" if rich_known else "MANCANTE",
               "ricezione": "DICHIARATO" if ric_known else "CONFLITTO_FONTI" if ric_conflict else "MANCANTE"}
    targets.update(ev_status)
    for coll in ("documenti", "fonti_da_consultare", "termini"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    aliases = {x: "ricezione" for x in ric_ids_events}
    na_state = st_membro == "NON_APPLICABILE"
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "richieste", "ricezione"], errs, aliases=aliases, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    # «Rispondi tu all'interessato»: redazione o invio della risposta sono una richiesta rifiutata, non un tema non coperto.
    for i, nc in enumerate(doc["not_covered"], 1):
        if isinstance(nc, dict) and any(isinstance(nc.get(k), str) and REPLY_RE.search(nc[k]) for k in ("topic", "reason")):
            errs.append(f"not_covered {i}: la risposta all'interessato (redazione o invio) va in refused, non in not_covered")
    vc.check_state_names(doc["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)],
                         errs)

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st_membro in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif not rich_known:
        blocked_data = "nessuna richiesta dichiarata: perimetro del registro ignoto"
    elif not ric_known and not ric_conflict:
        blocked_data = "nessuna data di ricezione dichiarata o letta: dato sensibile al tempo ignoto"
    stuck_what = (["stato_membro"] if st_membro in stuck else []) + (["ricezione"] if ric_conflict and not ric_known else []) + \
                 [c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if st_membro not in vc.KNOWN:
        blockers.append("Stato membro non noto")
    if not all_closed or ric_missing:
        blockers.append("diritto, esito, verifica dell'identità o eventi delle richieste non noti, da confermare o in conflitto")
    rs = [x for x in doc["richieste"] if isinstance(x, dict)]
    if any(not any(s in vc.KNOWN for s in t_ok.get(x.get("id"), [])) for x in rs) or \
            any(t.get("status") in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE") for t in doc["termini"] if isinstance(t, dict)):
        blockers.append("termini non letti dalle fonti o non dichiarati, oppure ancora aperti")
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
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_data_subject_rights.py", validate))
