#!/usr/bin/env python3
"""Validatore della scheda di lavoro di gdpr-security (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_gdpr_security.py scheda.json

Controlla struttura (chiavi esatte, null al posto dei segnaposto), stati del vocabolario skills-core
0.4.0, le dieci aree di lavoro (etichette dichiarate come tali, NON l'elenco normativo e NON l'elenco
delle aree di cybersecurity-skills/nis2-security-measures) con stato coerente con le evidenze (VERIFICATO
solo con almeno un'evidenza esaminata e datata; DICHIARATO senza evidenze esaminate; MANCANTE senza
evidenze), copertura dei documenti (integrale, estratto, solo indice) con data completa per VERIFICATO,
lacune come assenza di evidenza, documentazione da raccogliere con riferimenti esistenti, fonti per
categoria, rinvii testuali a cybersecurity-skills/nis2-security-measures (se l'utente dichiara la
sovrapposizione NIS2) e a risk-management-skills/risk-assessment (analisi dei rischi), esito determinato
dalle regole, assenza di punteggi, giudizi di adeguatezza, prodotti, norme, soglie, importi e termini a
memoria e di dati personali di persone fisiche. Le dieci aree sono elencate anche con esito BLOCCATO
(vuote solo con Stato membro NON_APPLICABILE). NON valuta l'adeguatezza delle misure e NON verifica che
documenti e fonti esistano o dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "gdpr-security"
ORCHESTRATOR = "gdpr-orchestrator"
NIS2_SECURITY = "cybersecurity-skills/nis2-security-measures"
RISK_SKILL = "risk-management-skills/risk-assessment"
ROOT = pathlib.Path(__file__).resolve().parents[1]
# Etichette di lavoro per ordinare le evidenze: NON sono l'elenco delle misure del testo normativo.
AREE = {
    "progettazione_default": "Progettazione e impostazioni predefinite",
    "dati_necessari_conservazione": "Dati raccolti e tempi di conservazione",
    "protezione_dei_dati": "Pseudonimizzazione e cifratura dei dati",
    "profili_accessi": "Profili e accessi",
    "tracciabilita_eventi": "Registrazione degli eventi",
    "copie_ripristino": "Copie di sicurezza e ripristino",
    "prove_verifica": "Prove e verifiche periodiche",
    "persone_autorizzate": "Istruzioni e formazione delle persone autorizzate",
    "fornitori_misure": "Misure concordate con i fornitori",
    "supporti_dispositivi": "Supporti e dispositivi",
}
CATEGORIE = {"testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita", "norme_tecniche"}
RICHIESTE = ("testo_regolamento", "normativa_nazionale", "linee_guida_comitato", "provvedimenti_autorita")
ESSENZIALI_FONTI = ("testo_regolamento",)
ORIGINI = {"fonte", "dichiarato_utente", "proposto"}
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason", "stato_membro", "ambito_scheda",
            "sovrapposizione_nis2_dichiarata", "aree_etichette_di_lavoro", "aree", "lacune", "documentazione_da_raccogliere",
            "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused"}
LISTS = ("aree", "lacune", "documentazione_da_raccogliere", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
OPERATIONAL = ("aree", "lacune", "documentazione_da_raccogliere", "fonti_da_consultare", "questions")
AREA_KEYS = {"id", "etichetta", "status", "note", "evidenze", "fonti"}
AREA_STATUSES = {"VERIFICATO", "DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE"}
EVID_KEYS = {"id", "descrizione", "fornito", "copertura"} | vc.META
EVID_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE"}
LACUNA_KEYS = {"id", "area_id", "descrizione", "status", "note"}
DOC_KEYS = {"id", "area_id", "descrizione", "origine", "fonte_id", "riferimento_fonte", "status", "note"}
DOC_STATUSES = {"VERIFICATO", "DICHIARATO", "PROPOSTA", "DA_CONFERMARE"}
EL_STATUSES = vc.FACT_STATUSES | {"NON_APPLICABILE"}

VENDORS = ("microsoft|cisco|fortinet|palo alto|check point|crowdstrike|sentinelone|splunk|okta|cyberark|sophos|"
           "trend micro|kaspersky|symantec|mcafee|qradar|wazuh|nessus|tenable|qualys|rapid7|veeam|vmware|azure|aws|"
           "amazon|google|oracle|ibm|elastic|snort|darktrace|zscaler|cloudflare|bitlocker|veracrypt|keepass|lastpass|bitwarden")
EXTRA_KEY_PARTS = ("prodott", "vendor", "fornitore_consigliato", "soluzion", "tool", "strumento", "benchmark",
                   "percentuale", "copertura_", "priorita", "ritenzione_valutat")
EXTRA_ASSERTIVE = [
    rf"\b({VENDORS})\b",
    r"\b(adottare|acquistare|installare|implementare|introdurre|attivare|scegliere|utilizzare|usare)\s+(un|una|il|lo|la|l')?\s*"
    r"(prodott\w+|soluzion\w+|strument\w+|software|piattaform\w+|tool|sistem\w+)\b",
    r"\bprodott\w+\s+(consigliat\w+|migliore|raccomandat\w+)",
    r"\b(le\s+)?(dieci\s+)?aree\s+(sono|corrispondono)\s+(all'|l')?elenco\s+normativo",
    r"\b(il\s+)?(livello|grado)\s+(è|risulta|appare|sarebbe)\s+(\w+\s+)?(alt\w+|medi\w+|bass\w+|elevat\w+|buon\w+)",
    r"\b(le\s+)?misure\s+(sono|risultano|appaiono)\s+(non\s+)?(\w+\s+)?(buon\w+|ottim\w+|robust\w+|solid\w+|debol\w+|scars\w+|bast\w+)",
]
EXTRA_WORDS = [r"\b(buon[oa]|ottim[oa]|discret[oa]|scars[oa]|debol\w+|solid\w+|robust\w+|matur[oai])\b",
               r"\b(alto|medio|bassa|basso|elevato)\s+(livello|grado)\b"]


def repo_skills():
    return {p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name not in (SELF, ORCHESTRATOR)}


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, EXTRA_KEY_PARTS, EXTRA_ASSERTIVE, EXTRA_WORDS)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    outcome = doc["outcome"]
    allowed_rinvii = (repo_skills() if skills is None else set(skills)) | {NIS2_SECURITY, RISK_SKILL}
    if doc["aree_etichette_di_lavoro"] is not True:
        errs.append("aree_etichette_di_lavoro: deve essere true (le aree sono etichette di lavoro, non l'elenco normativo)")

    facts = {}
    for k in ("stato_membro", "ambito_scheda"):
        facts[k] = doc[k]
        if not vc.check_fact(doc[k], k, errs, EL_STATUSES if k == "stato_membro" else vc.FACT_STATUSES):
            return errs
    if not vc.check_fact(doc["sovrapposizione_nis2_dichiarata"], "sovrapposizione_nis2_dichiarata", errs, EL_STATUSES, boolean=True):
        return errs
    st = {k: facts[k].get("status") for k in facts}
    na_state = st["stato_membro"] == "NON_APPLICABILE"

    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], CATEGORIE, errs)
    cats = vc.sources_by_category(doc["fonti_da_consultare"])

    # --- aree ---
    aree = doc["aree"]
    area_status, all_evid = {}, []
    seen_areas = set()
    for i, a in enumerate(aree, 1):
        lab = f"area {i}"
        if not vc.keys_exact(a, AREA_KEYS, lab, errs):
            continue
        aid = a.get("id")
        if aid not in AREE:
            errs.append(f"{lab}: id '{aid}' non ammesso (ammessi: {', '.join(AREE)})")
        elif aid in seen_areas:
            errs.append(f"{lab}: area '{aid}' duplicata")
        seen_areas.add(aid)
        if vc.is_placeholder(a.get("etichetta")):
            errs.append(f"{lab}: etichetta reale richiesta")
        s = a.get("status")
        if s not in vc.STATUSES:
            errs.append(f"{lab}: stato '{s}' fuori dal vocabolario skills-core 0.4.0")
            continue
        if s not in AREA_STATUSES:
            errs.append(f"{lab}: stato {s} non ammesso (ammessi: {', '.join(sorted(AREA_STATUSES))})")
        vc.opt_text(a.get("note"), f"{lab}: note", errs)
        if s == "VERIFICATO":
            vc.check_not_index_only([("note", a.get("note"))], lab, errs)
        if s in ("DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE") and a.get("note") is None:
            errs.append(f"{lab}: {s} richiede una nota (messaggio dell'utente con data, o motivo)")
        if s == "CONFLITTO_FONTI":
            vc.check_fonti_conflitto(a.get("fonti"), lab, errs)
        elif a.get("fonti") != []:
            errs.append(f"{lab}: fonti ammesse solo con CONFLITTO_FONTI (altrimenti elenco vuoto)")
        evs = a.get("evidenze")
        if not isinstance(evs, list):
            errs.append(f"{lab}: evidenze deve essere un elenco")
            continue
        for j, e in enumerate(evs, 1):
            elab = f"{lab}, evidenza {j}"
            if not vc.keys_exact(e, EVID_KEYS, elab, errs):
                continue
            if vc.is_placeholder(e.get("descrizione")):
                errs.append(f"{elab}: descrizione reale richiesta (descrizione del documento, non il suo contenuto)")
            if not isinstance(e.get("fornito"), bool):
                errs.append(f"{elab}: fornito deve essere true o false")
            vc.check_meta(e, elab, errs, EVID_STATUSES, True, value_needs_value=False)
            es = e.get("status")
            if e.get("fornito") is False and (es == "VERIFICATO" or e.get("examined") is True):
                errs.append(f"{elab}: documento non fornito: non può essere esaminato né VERIFICATO")
            if e.get("fornito") is True and es == "DICHIARATO":
                errs.append(f"{elab}: fornito true ma stato DICHIARATO: un documento fornito si esamina")
            all_evid.append(e)
        vc.check_copertura([e for e in evs if isinstance(e, dict)], errs, lab + ", evidenza", estratto_verificato=True)
        ver = sum(1 for e in evs if isinstance(e, dict) and e.get("status") == "VERIFICATO")
        dich = sum(1 for e in evs if isinstance(e, dict) and e.get("status") == "DICHIARATO")
        if s == "VERIFICATO" and not ver:
            errs.append(f"{lab}: VERIFICATO richiede almeno un'evidenza con stato VERIFICATO (documento fornito ed esaminato)")
        if s == "DICHIARATO" and ver:
            errs.append(f"{lab}: con un'evidenza esaminata lo stato è VERIFICATO, non DICHIARATO")
        if s in ("MANCANTE", "NON_APPLICABILE") and (ver or dich):
            errs.append(f"{lab}: {s} incompatibile con evidenze VERIFICATO o DICHIARATO")
        if isinstance(aid, str):
            area_status[aid] = s
    vc.unique_ids(all_evid, "evidenze delle aree", errs)
    if aree and not na_state and seen_areas != set(AREE):
        errs.append("aree: servono tutte e dieci le aree (mancano: " + ", ".join(sorted(set(AREE) - seen_areas)) + ")")
    if not aree and not na_state and outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"):
        errs.append("aree: anche con esito BLOCCATO le dieci aree sono elencate (MANCANTE se non c'è evidenza, DA_CONFERMARE se è dubbia, "
                    "DICHIARATO o VERIFICATO se c'è evidenza dichiarata o esaminata), ciascuna con la sua lacuna: non restano vuote")

    # --- lacune: assenza di evidenza, mai giudizio ---
    for i, l in enumerate(doc["lacune"], 1):
        lab = f"lacuna {i}"
        if not vc.keys_exact(l, LACUNA_KEYS, lab, errs):
            continue
        if l.get("area_id") not in area_status:
            errs.append(f"{lab}: area_id '{l.get('area_id')}' non è l'id di un'area della scheda")
        elif area_status[l["area_id"]] == "NON_APPLICABILE":
            errs.append(f"{lab}: l'area è NON_APPLICABILE: nessuna lacuna")
        if vc.is_placeholder(l.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (evidenza non fornita o non esaminata, non un giudizio)")
        if l.get("status") not in ("MANCANTE", "DA_CONFERMARE"):
            errs.append(f"{lab}: stato '{l.get('status')}' non ammesso (ammessi: MANCANTE, DA_CONFERMARE)")
        vc.opt_text(l.get("note"), f"{lab}: note", errs)
        if l.get("status") == "DA_CONFERMARE" and l.get("note") is None:
            errs.append(f"{lab}: DA_CONFERMARE richiede una nota")
    vc.unique_ids(doc["lacune"], "lacune", errs)
    with_gap = {l.get("area_id") for l in doc["lacune"] if isinstance(l, dict)}
    for aid, s in area_status.items():
        if s not in ("VERIFICATO", "NON_APPLICABILE") and aid not in with_gap:
            errs.append(f"area {aid}: stato {s}: serve almeno una lacuna che indichi l'evidenza non esaminata")

    # --- documentazione da raccogliere ---
    for i, d in enumerate(doc["documentazione_da_raccogliere"], 1):
        lab = f"documentazione {i}"
        if not vc.keys_exact(d, DOC_KEYS, lab, errs):
            continue
        if d.get("area_id") not in area_status:
            errs.append(f"{lab}: area_id '{d.get('area_id')}' non è l'id di un'area della scheda")
        if vc.is_placeholder(d.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (tipo di documento, senza prodotti)")
        vc.check_derived(d, lab, errs, by_id, DOC_STATUSES, ORIGINI)
    vc.unique_ids(doc["documentazione_da_raccogliere"], "documentazione_da_raccogliere", errs)

    # --- domande, rinvii ---
    targets = {k: st[k] for k in st}
    targets["sovrapposizione_nis2_dichiarata"] = doc["sovrapposizione_nis2_dichiarata"].get("status")
    for coll in ("lacune", "documentazione_da_raccogliere", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    for aid, s in area_status.items():
        targets.setdefault(aid, s)
    vc.check_questions(doc["questions"], targets, [] if na_state else ["stato_membro", "ambito_scheda"], errs, doc=doc)
    vc.check_state_names(facts["stato_membro"].get("value"),
                         [(f"fonte {i}: descrizione", f.get("descrizione")) for i, f in enumerate(doc["fonti_da_consultare"], 1) if isinstance(f, dict)] +
                         [(f"documentazione {i}: descrizione", d.get("descrizione")) for i, d in enumerate(doc["documentazione_da_raccogliere"], 1) if isinstance(d, dict)],
                         errs)
    gap_ids = {l.get("id") for l in doc["lacune"] if isinstance(l, dict)} | set(area_status)
    if (aree and not na_state and st["stato_membro"] in vc.KNOWN and st["ambito_scheda"] in vc.KNOWN
            and area_status and all(v in ("MANCANTE", "NON_APPLICABILE") for v in area_status.values())
            and not any(isinstance(x, dict) and x.get("resolves") in gap_ids for x in doc["questions"])):
        errs.append("questions: nessuna area ha evidenza (tutte MANCANTE o NON_APPLICABILE) e nessun documento: serve una domanda sui documenti disponibili "
                    "(resolves: id di una lacuna o di un'area)")
    vc.check_aux(doc, allowed_rinvii, SELF, errs)
    rinvii = {r.get("skill") for r in doc["rinvii"] if isinstance(r, dict)}
    sn = doc["sovrapposizione_nis2_dichiarata"]
    if not na_state and sn.get("status") in vc.KNOWN and sn.get("value") is True and NIS2_SECURITY not in rinvii:
        errs.append(f"rinvii: l'utente dichiara la sovrapposizione con le misure NIS2: serve il rinvio testuale a {NIS2_SECURITY}")
    if aree and not na_state and RISK_SKILL not in rinvii:
        errs.append(f"rinvii: l'analisi dei rischi resta fuori: serve il rinvio testuale a {RISK_SKILL}")

    # --- esito ---
    unknown, stuck = {"MANCANTE", "DA_CONFERMARE"}, {"CONFLITTO_FONTI", "NON_VERIFICABILE"}
    na = "stato membro NON_APPLICABILE (l'utente dichiara di non operare nell'Unione)" if na_state else None
    blocked_data = None
    if st["stato_membro"] in unknown:
        blocked_data = "Stato membro non noto: non si sa quale normativa nazionale consultare"
    elif st["ambito_scheda"] in unknown:
        blocked_data = "soggetto o sistemi coperti dalla scheda non noti: perimetro ignoto"
    stuck_what = [k for k in ("stato_membro", "ambito_scheda") if st[k] in stuck] + [
        c for c in ESSENZIALI_FONTI if any(s in stuck for s in cats.get(c, []))]
    blocked_fonti = ("dato o fonte essenziale in CONFLITTO_FONTI o NON_VERIFICABILE (" + ", ".join(stuck_what) + ")") if stuck_what else None
    blockers = []
    if any(st[k] not in vc.KNOWN for k in st):
        blockers.append("Stato membro o ambito della scheda non noti")
    if sn.get("status") not in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE"):
        blockers.append("sovrapposizione con le misure NIS2 non dichiarata")
    if any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in area_status.values()) or len(area_status) != len(AREE):
        blockers.append("aree senza evidenza esaminata")
    if doc["lacune"]:
        blockers.append("lacune aperte")
    for c in RICHIESTE:
        if not cats.get(c) or any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in cats[c]):
            blockers.append(f"fonti '{c}' non esaminate")
            break
    if any(s not in ("VERIFICATO", "NON_APPLICABILE") for s in cats.get("norme_tecniche", [])):
        blockers.append("fonti 'norme_tecniche' non esaminate")
    if "VERIFICATO" not in cats.get("testo_regolamento", []):
        blockers.append("nessuna fonte 'testo_regolamento' esaminata")
    if doc["questions"] or doc["refused"] or doc["not_covered"]:
        blockers.append("domande aperte, richieste rifiutate o temi non coperti")
    if outcome in vc.OUTCOMES and not na and not blocked_data and not blocked_fonti:
        missing = sorted(set(RICHIESTE) - set(cats))
        if missing:
            errs.append("fonti_da_consultare: la scheda operativa elenca almeno le categorie " + ", ".join(RICHIESTE) + " (mancano: " + ", ".join(missing) + ")")
        if not aree:
            errs.append("aree: la scheda operativa elenca le dieci aree (anche con stato MANCANTE)")
    vc.decide_outcome(outcome, errs, not_applicable=na, blocked_data=blocked_data, blocked_fonti=blocked_fonti,
                      blockers=blockers, operational_lists=OPERATIONAL, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_gdpr_security.py", validate))
