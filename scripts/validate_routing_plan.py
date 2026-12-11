#!/usr/bin/env python3
"""Validatore del piano di instradamento dell'orchestratore (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_routing_plan.py piano.json

Controlla struttura, esistenza delle skill citate, ordine rispetto ai prerequisiti
della mappa (gdpr-orchestrator/references/routing-map.md), stati dal vocabolario
skills-core 0.4.0, coerenza tra prerequisiti, ready, domande ed esito, assenza di
campi di conclusione (il testo che CITA la richiesta dell'utente è escluso dal
controllo sulle frasi), rinvii solo da elenco dichiarato nella mappa e senza link. NON valuta la correttezza
giuridica né se il messaggio dell'utente è stato interpretato bene.
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORCHESTRATOR = "gdpr-orchestrator"
MAP_PATH = ROOT / ORCHESTRATOR / "references" / "routing-map.md"
THIS_REPO = "GDPR-skills"

STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI"}
# Stati che impediscono ready=true (il dato non è acquisito in modo utilizzabile).
BLOCKING = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"}
MAX_QUESTIONS = 3

# Segnaposto: rifiutato solo il valore INTERO del campo (confronto senza spazi né punteggiatura,
# maiuscole irrilevanti). "volumi non indicati" è un'etichetta descrittiva ammessa; "non indicato" no.
PLACEHOLDERS = {"nd", "na", "nonindicato", "nonindicata", "nonindicati", "nonindicate", "nonspecificato",
                "nonspecificata", "tbd", "tba", "todo", "dadefinire", "dacompilare", "xxx",
                "loremipsum", "null", "none", "nessuno", "boh"}
TOP_KEYS = {"plan_version", "request_summary", "outcome", "outcome_reason", "steps", "questions",
            "not_covered", "referrals", "refused", "notes"}
TOP_OPTIONAL = {"notes"}
NOTE_KEYS = {"step", "text"}
STEP_KEYS = {"order", "skill", "reason", "prerequisites", "ready", "deadline_note", "inputs_needed"}
PREREQ_KEYS = {"id", "status", "skill", "note"}
QUESTION_KEYS = {"id", "text", "blocks", "resolves"}
QUESTION_OPTIONAL = {"resolves"}

FORBIDDEN_KEY_PARTS = ("conform", "certific", "parere", "legal_opinion", "conclusion", "verdett",
                       "classific", "rischio", "risk", "complian")
FORBIDDEN_KEYS_EXACT = {"ruolo", "ruolo_assegnato", "base_giuridica", "dpia_obbligatoria",
                        "notifica_dovuta", "role", "lawful_basis"}
FORBIDDEN_PHRASES = [
    r"\b(è|sei|siete|risulta|risultano|sono)\s+(non\s+)?conform",
    r"\brischio\s+(alto|elevato|basso|medio|limitato|inaccettabile)\b",
    r"\b(dpia|valutazione d'impatto)\s+(è\s+)?(obbligatoria|necessaria|non necessaria|dovuta)\b",
    r"\b(è|va|deve essere)\s+notificat[oa]\b",
    r"\bnotifica\s+(è\s+)?(dovuta|obbligatoria)\b",
]
LINK_RE = re.compile(r"https?://|\]\(|\.md\b|\.\./|www\.", re.I)
TERM_RE = re.compile(r"\d+\s*(ore|ora|giorni|giorno|mesi|mese|settimane|h)\b", re.I)


def repo_skills():
    return sorted(p.parent.name for p in ROOT.glob("*/SKILL.md") if p.parent.name != ORCHESTRATOR)


def load_map(path=MAP_PATH):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    m = re.search(r"```json routing-data\n(.*?)\n```", text, re.S)
    if not m:
        raise ValueError("blocco 'json routing-data' assente nella routing-map")
    return json.loads(m.group(1))


def is_placeholder(v):
    if not isinstance(v, str):
        return True
    s = re.sub(r"[\W_]+", "", v.casefold())
    return (not s) or s in PLACEHOLDERS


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
    """True per i testi che CITANO la richiesta dell'utente: request_summary e refused[].request."""
    return path == "/request_summary" or re.fullmatch(r"/refused\[\d+\]/request", path) is not None


def check_forbidden(plan):
    errs = []
    for path, key, _ in _walk(plan):
        n = _norm_key(key)
        if n in FORBIDDEN_KEYS_EXACT or any(p in n for p in FORBIDDEN_KEY_PARTS):
            errs.append(f"campo di conclusione non ammesso: {path}")
    for path, s in _strings_path(plan):
        if _is_quoted(path):
            continue
        for rx in FORBIDDEN_PHRASES:
            if re.search(rx, s, re.I):
                errs.append(f"formula di conclusione non ammessa: '{s[:60]}'")
                break
    return errs


def _opt_text(v, label, errs):
    if v is not None and is_placeholder(v):
        errs.append(f"{label}: usare null oppure un testo reale (segnaposto o vuoto rifiutato)")


def _check_keys(obj, allowed, label, errs, required=None):
    if not isinstance(obj, dict):
        errs.append(f"{label}: atteso oggetto")
        return False
    extra = sorted(set(obj) - allowed)
    missing = sorted((required or allowed) - set(obj))
    errs.extend(f"{label}: campo sconosciuto '{k}'" for k in extra)
    errs.extend(f"{label}: campo mancante '{k}'" for k in missing)
    return not (extra or missing)


def validate(plan, skills=None, rmap=None):
    """Restituisce l'elenco degli errori (vuoto = piano valido)."""
    skills = set(repo_skills() if skills is None else skills)
    rmap = load_map() if rmap is None else rmap
    rules = rmap["skills"]
    if not isinstance(plan, dict):
        return ["il piano deve essere un oggetto JSON"]
    errs = check_forbidden(plan)
    if not _check_keys(plan, TOP_KEYS, "piano", errs, required=TOP_KEYS - TOP_OPTIONAL):
        return errs
    if plan.get("plan_version") != "1.0":
        errs.append("plan_version: atteso '1.0'")
    if is_placeholder(plan.get("request_summary")):
        errs.append("request_summary: testo reale richiesto")
    outcome = plan.get("outcome")
    if outcome not in OUTCOMES:
        errs.append(f"outcome: '{outcome}' non ammesso (ammessi: {', '.join(sorted(OUTCOMES))})")
    reason = plan.get("outcome_reason")
    if outcome == "COMPLETO":
        if reason is not None:
            errs.append("outcome_reason: deve essere null se l'esito è COMPLETO")
    elif outcome in OUTCOMES and is_placeholder(reason):
        errs.append("outcome_reason: motivo reale richiesto se l'esito non è COMPLETO")
    for key in ("steps", "questions", "not_covered", "referrals", "refused"):
        if not isinstance(plan.get(key), list):
            errs.append(f"{key}: atteso elenco")
    if errs and any(not isinstance(plan.get(k), list) for k in ("steps", "questions", "not_covered", "referrals", "refused")):
        return errs

    notes = plan.get("notes", [])
    if not isinstance(notes, list):
        errs.append("notes: atteso elenco")
        notes = []
    for i, n in enumerate(notes, 1):
        if _check_keys(n, NOTE_KEYS, f"nota {i}", errs):
            if not isinstance(n.get("step"), int) or isinstance(n.get("step"), bool) or not 1 <= n["step"] <= len(plan["steps"]):
                errs.append(f"nota {i}: step deve essere l'order di un passo esistente")
            if is_placeholder(n.get("text")) or len(n["text"].strip()) < 10:
                errs.append(f"nota {i}: testo reale richiesto")

    steps = plan["steps"]
    by_skill = {}
    ok_steps = []
    for i, st in enumerate(steps, 1):
        lab = f"passo {i}"
        if not _check_keys(st, STEP_KEYS, lab, errs):
            continue
        if st.get("order") != i:
            errs.append(f"{lab}: order deve essere {i} (sequenza 1..n senza salti)")
        sk = st.get("skill")
        if sk == ORCHESTRATOR:
            errs.append(f"{lab}: l'orchestratore non può essere un passo del piano")
        elif sk not in skills:
            errs.append(f"{lab}: la skill '{sk}' non esiste nel repo")
        elif sk in by_skill:
            errs.append(f"{lab}: skill '{sk}' già presente nel passo {by_skill[sk]['order']}")
        else:
            by_skill[sk] = st
        r = st.get("reason")
        if is_placeholder(r) or len(r.strip()) < 15:
            errs.append(f"{lab}: reason deve essere un motivo reale (almeno 15 caratteri, non segnaposto)")
        if not isinstance(st.get("ready"), bool):
            errs.append(f"{lab}: ready deve essere true o false")
        _opt_text(st.get("deadline_note"), f"{lab}: deadline_note", errs)
        ins = st.get("inputs_needed")
        if not isinstance(ins, list) or any(is_placeholder(x) for x in ins):
            errs.append(f"{lab}: inputs_needed deve essere un elenco di testi reali")
        pre = st.get("prerequisites")
        if not isinstance(pre, list):
            errs.append(f"{lab}: prerequisites deve essere un elenco")
            continue
        for j, p in enumerate(pre, 1):
            pl = f"{lab}, prerequisito {j}"
            if not _check_keys(p, PREREQ_KEYS, pl, errs, required={"id", "status"}):
                continue
            if is_placeholder(p.get("id")):
                errs.append(f"{pl}: id reale richiesto")
            if p.get("status") not in STATUSES:
                errs.append(f"{pl}: stato '{p.get('status')}' fuori dal vocabolario skills-core 0.4.0")
            if p.get("skill") is not None and p.get("skill") not in skills:
                errs.append(f"{pl}: la skill '{p.get('skill')}' non esiste nel repo")
            _opt_text(p.get("note"), f"{pl}: note", errs)
            if p.get("status") == "DICHIARATO" and p.get("note") is None:
                errs.append(f"{pl}: DICHIARATO richiede una nota che citi il messaggio dell'utente (e la sua data, se nota)")
        ok_steps.append(st)

    # regole della mappa
    needs_question = set()
    for st in ok_steps:
        sk = st.get("skill")
        if sk not in by_skill or by_skill[sk] is not st or sk not in rules:
            continue
        if not isinstance(st.get("prerequisites"), list):
            continue
        lab = f"passo {st['order']} ({sk})"
        rule = rules[sk]
        pre = [p for p in st["prerequisites"] if isinstance(p, dict)]
        blocking_own = [p for p in pre if p.get("status") in BLOCKING]
        dep_blocked = False
        if rule.get("first") and st["order"] != 1:
            errs.append(f"{lab}: deve essere il primo passo (sensibile al tempo)")
        for req in rule.get("requires", []):
            if req in by_skill:
                if by_skill[req]["order"] > st["order"]:
                    errs.append(f"{lab}: richiede '{req}' PRIMA (ora è al passo {by_skill[req]['order']})")
                elif by_skill[req].get("ready") is False:
                    dep_blocked = True
            else:
                entry = [p for p in pre if p.get("skill") == req]
                if not entry:
                    errs.append(f"{lab}: prerequisito '{req}' assente (aggiungere il passo o un prerequisito con skill e stato)")
                elif all(p.get("status") == "NON_APPLICABILE" for p in entry):
                    errs.append(f"{lab}: il prerequisito '{req}' è obbligatorio, non può essere NON_APPLICABILE")
        for aft in rule.get("after_if_present", []):
            if aft in by_skill and by_skill[aft]["order"] > st["order"]:
                errs.append(f"{lab}: deve seguire '{aft}' (ora è al passo {by_skill[aft]['order']})")
        ids = {p.get("id") for p in pre}
        for fact in rule.get("required_facts", []) + rule.get("trigger_facts", []):
            entry = [p for p in pre if p.get("id") == fact]
            if not entry:
                errs.append(f"{lab}: dato necessario '{fact}' non dichiarato tra i prerequisiti")
                continue
            for p in entry:
                if p.get("status") == "NON_APPLICABILE":
                    errs.append(f"{lab}: il dato '{fact}' è necessario, non può essere NON_APPLICABILE")
                if p.get("status") == "DICHIARATO" and p.get("note") is None:
                    errs.append(f"{lab}: il dato '{fact}' è DICHIARATO: la nota deve citare il messaggio dell'utente (e la sua data, se nota)")
        for fact in rule.get("trigger_facts", []):
            for p in pre:
                if p.get("id") == fact and p.get("status") not in ("DICHIARATO", "VERIFICATO"):
                    errs.append(f"{lab}: skill di contesto, il fatto '{fact}' deve essere DICHIARATO o VERIFICATO (altrimenti il passo non va incluso)")
        if rule.get("time_sensitive"):
            dn = st.get("deadline_note")
            if is_placeholder(dn):
                errs.append(f"{lab}: skill sensibile al tempo, deadline_note obbligatoria")
            elif TERM_RE.search(dn):
                errs.append(f"{lab}: deadline_note non deve riportare termini calcolati (li verifica la skill)")
        if st.get("ready") is True:
            for aft in rule.get("after_if_present", []):
                prev = by_skill.get(aft)
                if prev is not None and prev["order"] < st["order"] and prev.get("ready") is False:
                    if not any(isinstance(n, dict) and n.get("step") == st["order"] and isinstance(n.get("text"), str)
                               and aft in n["text"] for n in notes):
                        errs.append(f"{lab}: pronto ma il passo consigliato prima '{aft}' non è pronto: aggiungere in notes una nota per il passo {st['order']} che citi '{aft}'")
            if blocking_own:
                errs.append(f"{lab}: ready=true ma prerequisito {blocking_own[0].get('id')} è {blocking_own[0].get('status')}")
            if dep_blocked:
                errs.append(f"{lab}: ready=true ma dipende da un passo non pronto")
        elif st.get("ready") is False:
            if blocking_own:
                needs_question.add(st["order"])
            elif not dep_blocked:
                errs.append(f"{lab}: ready=false senza prerequisito bloccante né dipendenza da un passo non pronto")

    # domande
    qs = plan["questions"]
    if len(qs) > MAX_QUESTIONS:
        errs.append(f"questions: massimo {MAX_QUESTIONS} domande per volta (trovate {len(qs)})")
    asked, qids, resolved_ids = set(), set(), set()
    orders = {st.get("order"): st for st in steps if isinstance(st, dict)}
    for i, q in enumerate(qs, 1):
        ql = f"domanda {i}"
        if not _check_keys(q, QUESTION_KEYS, ql, errs, required=QUESTION_KEYS - QUESTION_OPTIONAL):
            continue
        if is_placeholder(q.get("id")) or q.get("id") in qids:
            errs.append(f"{ql}: id reale e univoco richiesto")
        qids.add(q.get("id"))
        if is_placeholder(q.get("text")) or len(q["text"].strip()) < 10:
            errs.append(f"{ql}: testo reale richiesto")
        bl = q.get("blocks")
        if not isinstance(bl, list) or any(not isinstance(b, int) or isinstance(b, bool) for b in bl):
            errs.append(f"{ql}: blocks deve essere un elenco di numeri di passo")
            continue
        if isinstance(q.get("text"), str) and q["text"].count("?") > 1:
            errs.append(f"{ql}: una domanda per voce: un solo punto interrogativo (un solo dato per domanda)")
        res = q.get("resolves")
        if res is not None and (is_placeholder(res)):
            errs.append(f"{ql}: resolves deve essere null/assente oppure l'id di un prerequisito")
        if not steps and bl:
            errs.append(f"{ql}: blocks deve essere vuoto se il piano non ha passi")
        if not bl and res is not None:
            errs.append(f"{ql}: domanda non bloccante (blocks vuoto): resolves deve essere assente o null")
        if bl and res is None:
            errs.append(f"{ql}: domanda bloccante: resolves deve indicare l'id del prerequisito che la risposta risolve")
        if res is not None and res in resolved_ids:
            errs.append(f"{ql}: una domanda per voce: '{res}' è già oggetto di un'altra domanda")
        if res is not None:
            resolved_ids.add(res)
        for b in bl:
            if b not in orders:
                errs.append(f"{ql}: blocks cita il passo {b}, che non esiste")
            elif orders[b].get("ready") is True:
                errs.append(f"{ql}: blocks cita il passo {b}, che è pronto")
            else:
                ids_b = [p.get("id") for p in orders[b].get("prerequisites", []) if isinstance(p, dict) and p.get("status") in BLOCKING]
                if res is not None and res not in ids_b:
                    errs.append(f"{ql}: blocks cita il passo {b}, ma '{res}' non è un suo prerequisito bloccante (la risposta non lo sblocca, neanche in parte)")
                else:
                    asked.add(b)
    for o in sorted(needs_question - asked):
        errs.append(f"passo {o}: non pronto per un prerequisito mancante o da confermare ma nessuna domanda lo cita")

    # altri elenchi
    for i, nc in enumerate(plan["not_covered"], 1):
        if _check_keys(nc, {"topic", "reason"}, f"not_covered {i}", errs):
            for f in ("topic", "reason"):
                if is_placeholder(nc.get(f)):
                    errs.append(f"not_covered {i}: {f} reale richiesto")
    repos = rmap.get("referral_repos", {})
    for i, rf in enumerate(plan["referrals"], 1):
        if _check_keys(rf, {"repo", "skill", "note"}, f"referrals {i}", errs):
            for f in ("repo", "note"):
                if is_placeholder(rf.get(f)):
                    errs.append(f"referrals {i}: {f} reale richiesto")
            if rf.get("skill") is not None and is_placeholder(rf.get("skill")):
                errs.append(f"referrals {i}: skill deve essere null oppure un nome reale (segnaposto rifiutato)")
            for f in ("repo", "skill", "note"):
                if isinstance(rf.get(f), str) and LINK_RE.search(rf[f]):
                    errs.append(f"referrals {i}: il rinvio è solo testo, niente link o percorsi ({f})")
            repo = rf.get("repo")
            if repo == THIS_REPO or rf.get("skill") in skills:
                errs.append(f"referrals {i}: la skill è di questo repo, va instradata come passo, non rinviata")
            elif isinstance(repo, str) and not is_placeholder(repo) and repo not in repos:
                errs.append(f"referrals {i}: il repo '{repo}' non è nell'elenco dei repo di rinvio della routing-map")
            elif rf.get("skill") is not None and repo in repos and rf["skill"] not in repos[repo].get("skills", []):
                errs.append(f"referrals {i}: la skill '{rf['skill']}' non è elencata per '{repo}' nella routing-map (usare null)")
    for i, rf in enumerate(plan["refused"], 1):
        if _check_keys(rf, {"request", "reason"}, f"refused {i}", errs):
            for f in ("request", "reason"):
                if is_placeholder(rf.get(f)):
                    errs.append(f"refused {i}: {f} reale richiesto")

    # coerenza dell'esito
    if outcome in OUTCOMES:
        n_ready = sum(1 for s in steps if isinstance(s, dict) and s.get("ready") is True)
        n_wait = len(steps) - n_ready
        # le domande non bloccanti (blocks vuoto) non impediscono COMPLETO
        blocking_q = any(isinstance(q, dict) and q.get("blocks") for q in qs)
        extra = bool(blocking_q or plan["not_covered"] or plan["refused"])
        if not steps and not qs and not (plan["refused"] or plan["not_covered"] or plan["referrals"]):
            errs.append("piano vuoto: nessun passo, domanda, rifiuto, tema non coperto o rinvio")
        if outcome == "COMPLETO":
            if not steps or n_wait or extra:
                errs.append("outcome COMPLETO richiede passi tutti pronti, nessuna domanda bloccante, nessun tema non coperto, nessun rifiuto")
        elif outcome == "BLOCCATO_DA_DATI":
            if n_ready:
                errs.append("outcome BLOCCATO_DA_DATI incompatibile con passi pronti (usare PARZIALE)")
            if not qs:
                errs.append("outcome BLOCCATO_DA_DATI richiede almeno una domanda")
        elif outcome == "PARZIALE":
            if steps and not n_ready:
                errs.append("outcome PARZIALE richiede almeno un passo pronto (con passi tutti non pronti è BLOCCATO_DA_DATI, anche se c'è un rifiuto)")
            if steps and n_ready and not (n_wait or extra):
                errs.append("tutti i passi sono pronti e non ci sono eccezioni: l'esito è COMPLETO")
            if not steps and qs:
                errs.append("piano senza passi con domande: l'esito è BLOCCATO_DA_DATI")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_routing_plan.py piano.json"); return 2
    try:
        plan = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
        errs = validate(plan)
    except (OSError, ValueError) as e:
        print(f"ERRORE lettura: {e}"); return 2
    for e in errs:
        print("ERRORE", e)
    print(f"FAIL ({len(errs)} errori)" if errs else "PASS")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
