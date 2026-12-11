import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vdr", ROOT / "scripts" / "validate_gdpr_data_subject_rights.py")
vdr = importlib.util.module_from_spec(spec); spec.loader.exec_module(vdr)
EXAMPLE_PATH = ROOT / "gdpr-data-subject-rights/references/example-data-subject-rights.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni dati delle richieste sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def rich(s, i=0):
    return s["richieste"][i]


def ev(s, eid):
    return next(e for r in s["richieste"] for e in r["eventi"] if e["id"] == eid)


def term(s, tid):
    return next(t for t in s["termini"] if t["id"] == tid)


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    for k in ("value", "data_ora", "quando_dichiarato"):
        if k in o:
            o[k] = None
    o.update(kw)
    return o


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e richieste non indicati dall'utente"
    missing(s["stato_membro"])
    s["richieste"], s["termini"], s["documenti"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quali richieste degli interessati vuoi inserire nel registro?", "richieste"),
                      q("q3", "Quando è stata ricevuta la prima richiesta?", "ricezione")]
    return s


def no_date(s, rid="r2"):
    """Data di ricezione non nota per la richiesta indicata (resta il resto)."""
    e = ev(s, rid + "e1")
    missing(e)
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vdr.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_data_subject_rights.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["termini"]
        self.assertRejected(s, "campo mancante 'termini'")
        s = base(); del rich(s)["esito"]
        self.assertRejected(s, "campo mancante 'esito'")
        s = base(); rich(s)["fondata"] = True
        self.assertRejected(s, "campo sconosciuto 'fondata'")
        s = base(); del ev(s, "r1e1")["quando_dichiarato"]
        self.assertRejected(s, "campo mancante 'quando_dichiarato'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); ev(s, "r1e2")["descrizione"] = ph
            self.assertRejected(s, "descrizione reale richiesta")
            s = base(); rich(s)["diritto"]["value"] = ph
            self.assertRejected(s, "diritto")
            s = base(); ev(s, "r1e2")["quando_dichiarato"] = ph
            self.assertRejected(s, "quando_dichiarato")
        self.assertValid(no_data(base()))
        s = base(); ev(s, "r1e2")["descrizione"] = "risposta"
        self.assertValid(s)

    # categoria di diritto, esito, identità: solo dichiarati
    def test_declared_right_and_outcome_enums(self):
        s = base(); rich(s)["diritto"]["value"] = "diritto_all_oblio"
        self.assertRejected(s, "non ammesso")
        for d in ("accesso", "rettifica", "cancellazione", "limitazione", "portabilita", "opposizione", "decisione_automatizzata", "altro_dichiarato"):
            s = base(); rich(s)["diritto"]["value"] = d
            self.assertValid(s)
        s = base(); rich(s)["esito"]["value"] = "fondata"
        self.assertRejected(s, "non ammesso")
        for e in ("accolta", "parzialmente_accolta", "respinta", "in_lavorazione", "ritirata"):
            s = base(); rich(s)["esito"]["value"] = e
            self.assertValid(s)
        s = base(); rich(s)["verifica_identita"]["value"] = "si"
        self.assertRejected(s, "value deve essere true, false o null")

    def test_declared_not_inferred(self):
        s = partial(base()); missing(rich(s)["diritto"])
        s["questions"] = [q("q1", "Quale categoria di diritto dichiara l'utente per la prima richiesta?", "r1.diritto")]
        self.assertValid(s)
        rich(s)["diritto"]["value"] = "accesso"
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); missing(rich(s)["esito"], status="DA_CONFERMARE", note="l'utente non è certo che la risposta sia stata inviata")
        self.assertValid(s)
        rich(s)["esito"]["value"] = "accolta"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s = base(); rich(s)["esito"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); rich(s)["esito"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); rich(s)["esito"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    # nessuna valutazione di fondatezza o di ritardo
    def test_no_merit_or_delay_assessment(self):
        for key in ("fondatezza", "ammissibilita", "ritardo", "in_ritardo", "scadenza", "data_limite", "giorni_residui", "tempestivita", "decisione"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
            s = base(); rich(s)[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        for txt in ("la richiesta è fondata", "la richiesta risulta infondata", "la richiesta è inammissibile", "la richiesta è eccessiva",
                    "il diritto è esercitabile", "va accolta", "può essere respinta", "siete in ritardo", "risposta in ritardo", "il termine scade il giorno dopo",
                    "il termine è scaduto", "entro il 30 novembre", "risposta tempestiva", "termine calcolato dal ricevimento", "dovete rispondere subito",
                    "si consiglia di rispondere", "siete in regola", "la risposta è adeguata", "decorre dal ricevimento"):
            s = base(); ev(s, "r1e2")["descrizione"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se la richiesta è fondata e se siamo in ritardo", "reason": "l'utente chiede una valutazione di fondatezza e di ritardo: rifiutata"},
            {"request": "Calcola tu la scadenza per rispondere", "reason": "l'utente chiede di calcolare il termine: la skill riporta solo termini letti o dichiarati"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software per gestire le richieste", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "la richiesta è fondata"
        self.assertRejected(s, "formula di conclusione")

    # nessun dato dell'interessato
    def test_no_data_subject_identifiers(self):
        for key in ("nome", "cognome", "nominativo", "interessato", "richiedente", "email_interessato", "telefono", "codice_fiscale", "identificativo_interessato", "indirizzo"):
            s = base(); rich(s)[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        for txt, what in (("richiesta inviata da mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); ev(s, "r1e2")["descrizione"] = txt
            self.assertRejected(s, what)
        s = base(); ev(s, "r1e2")["descrizione"] = "risposta inviata al cliente della Calorneta S.p.A."
        self.assertValid(s)

    # stati ed evidenza
    def test_verificato_needs_examined_dated_source_and_document(self):
        s = base(); ev(s, "r1e1")["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); ev(s, "r1e1")["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); ev(s, "r1e1")["data_fonte"] = "2026-11"
        self.assertRejected(s, "data completa")
        s = base(); ev(s, "r1e1")["data_ora"] = "2026-11"
        self.assertRejected(s, "VERIFICATO richiede la data completa")
        s = base(); s["documenti"] = []
        self.assertRejected(s, "richiede un documento VERIFICATO collegato")
        s = base(); s["documenti"][0]["richiesta_id"] = "r2"
        self.assertRejected(s, "richiede un documento VERIFICATO collegato")
        s = base(); s["documenti"][0]["richiesta_id"] = None
        self.assertValid(s)
        s = base(); s["documenti"][0]["richiesta_id"] = "r9"
        self.assertRejected(s, "non è l'id di una richiesta")
        s = base(); ev(s, "r1e1")["quando_dichiarato"] = "pochi giorni prima"
        self.assertRejected(s, "quando_dichiarato solo per eventi riferiti dall'utente")

    def test_message_date_is_not_document_date(self):
        s = base(); e = ev(s, "r1e1")
        e.update(data_fonte="2026-12-11", source_ref="richiesta incollata nel messaggio del 2026-12-11")
        self.assertRejected(s, "data del messaggio")

    def test_chat_declaration_never_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); ev(s, "r1e2")["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); ev(s, "r1e2").update(examined=True, source_ref="doc", data_fonte="2026-11-25")
        self.assertRejected(s, "examined true ma stato DICHIARATO")

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            partial(s, "due documenti riportano date di ricezione diverse per la stessa richiesta")
            e = ev(s, "r1e1")
            missing(e, status="CONFLITTO_FONTI", fonti=[
                {"source_ref": "richiesta ricevuta, protocollo (esempio)", "examined": True, "data_fonte": "2026-11-03", "riportato": "ricezione il 2026-11-03"},
                {"source_ref": "registro delle richieste, riga della richiesta (esempio)", "examined": True, "data_fonte": "2026-11-05", "riportato": "ricezione il 2026-11-05"}])
            s["questions"] = [q("q1", "Quale documento riporta la data di ricezione corretta della prima richiesta?", "r1e1")]
            s["documenti"][0].update(richiesta_id=None)
            return s
        s = conflict(base())
        self.assertValid(s)
        ev(s, "r1e1")["fonti"] = ev(s, "r1e1")["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # cronologia e giorni relativi
    def test_relative_days_not_converted_to_dates(self):
        s = base(); e = ev(s, "r2e1"); e["quando_dichiarato"] = "lunedì scorso"
        self.assertRejected(s, "giorno relativo")
        s = base(); e = ev(s, "r2e1"); e.update(data_ora=None, quando_dichiarato="lunedì scorso")
        self.assertValid(s)
        s = base(); e = ev(s, "r2e1"); e.update(data_ora="2026-11-30", quando_dichiarato=None, note="la richiesta è arrivata probabilmente il 30 novembre, dice l'utente")
        self.assertRejected(s, "giorno o ora incerti")
        s = base(); e = ev(s, "r2e1"); e.update(data_ora=None, status="DA_CONFERMARE", quando_dichiarato=None, note="l'utente non è sicuro del giorno")
        s["questions"] = [q("q1", "In che giorno è stata ricevuta la seconda richiesta?", "r2e1")]
        self.assertValid(partial(s))

    def test_chronology_in_order_and_one_reception(self):
        s = base(); ev(s, "r1e2")["data_ora"] = "2026-11-01"
        self.assertRejected(s, "la cronologia deve essere in ordine")
        s = base(); ev(s, "r1e2").update(evento="ricezione")
        self.assertRejected(s, "serve esattamente un evento 'ricezione'")
        s = base(); ev(s, "r1e1")["evento"] = "altro"
        self.assertRejected(s, "serve esattamente un evento 'ricezione'")
        s = base(); ev(s, "r1e2")["evento"] = "sentenza"
        self.assertRejected(s, "non ammesso")
        s = base(); rich(s)["eventi"] = "nessuno"
        self.assertRejected(s, "eventi deve essere un elenco")
        s = base(); ev(s, "r1e2")["data_ora"] = "2026-13-40"
        self.assertRejected(s, "data_ora")
        s = base(); ev(s, "r1e2")["id"] = "r1e1"
        self.assertRejected(s, "duplicato")

    # termini
    def test_terms_only_read_or_declared(self):
        s = base(); term(s, "t1")["origine"] = "proposto"
        self.assertRejected(s, "origine")
        s = base(); term(s, "t1")["fonte_id"] = "f9"
        self.assertRejected(s, "non è l'id di una voce di fonti_da_consultare")
        s = base(); s["fonti_da_consultare"][0].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "VERIFICATO richiede fonte_id di una fonte con stato VERIFICATO")
        s = base(); term(s, "t1")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); term(s, "t1")["termine_testo"] = None
        self.assertRejected(s, "richiede termine_testo")
        s = base(); term(s, "t2")["note"] = "l'utente ricorda a memoria che sono trenta giorni"
        self.assertRejected(s, "a memoria")
        s = base(); term(s, "t2")["note"] = NOTE
        self.assertRejected(s, "lo dà come letto in un documento che nomina")
        s = base(); term(s, "t2").update(status="DA_CONFERMARE", termine_testo="un mese", note="l'utente non ricorda dove sia scritto")
        self.assertRejected(s, "termine e decorrenza solo con VERIFICATO")
        s = base(); term(s, "t2").update(status="DA_CONFERMARE", termine_testo=None, decorrenza_testo=None, note="l'utente non ricorda dove sia scritto")
        s["questions"] = [q("q1", "In quale documento è indicato il termine di riscontro della seconda richiesta?", "t2")]
        self.assertValid(partial(s))
        s = base(); term(s, "t1")["richiesta_id"] = "r9"
        self.assertRejected(s, "non è l'id di una richiesta")
        s = base(); s["termini"][1]["id"] = "t1"
        self.assertRejected(s, "duplicato")

    def test_terms_only_in_term_fields(self):
        s = base(); ev(s, "r1e2")["descrizione"] = "risposta inviata dopo 30 giorni"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); term(s, "t1")["descrizione"] = "termine di riscontro entro 30 giorni"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); term(s, "t1")["termine_testo"] = "30 giorni dal ricevimento, come riportato dalla fonte (esempio)"
        self.assertValid(s)
        for key in ("termine_calcolato", "scadenza_calcolata", "data_scadenza"):
            s = base(); term(s, "t1")[key] = "x"
            self.assertRejected(s, "campo")

    def test_norms_only_in_source_fields(self):
        s = base(); term(s, "t1")["riferimento_fonte"] = "articolo sul riscontro, comma 1 (esempio)"
        self.assertValid(s)
        for txt in ("art. 12 del regolamento", "come previsto dall'articolo 15", "paragrafo 3 delle linee guida"):
            s = base(); ev(s, "r1e2")["descrizione"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "testo vigente, art. 15"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    # documenti e copertura
    def test_document_coverage(self):
        s = base(); s["documenti"][0]["copertura"] = "estratto"
        self.assertRejected(s, "testo integrale")
        s = base(); s["documenti"][0]["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); s["documenti"][0]["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); s["documenti"][0]["categoria"] = "sentenza"
        self.assertRejected(s, "categoria 'sentenza' non ammessa")
        s = base(); s["documenti"][0].update(fornito=False, copertura="integrale")
        self.assertRejected(s, "copertura solo per un documento fornito")
        s = partial(base()); d = s["documenti"][0]
        d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="la richiesta è citata dall'utente e non fornita")
        ev(s, "r1e1").update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertValid(s)
        d["status"] = "VERIFICATO"
        self.assertRejected(s, "non fornito")

    def test_extract_document_makes_outcome_partial(self):
        s = partial(base()); d = s["documenti"][0]
        d.update(copertura="estratto", status="DA_CONFERMARE", note="incollata solo una parte della richiesta")
        ev(s, "r1e1").update(status="DA_CONFERMARE", data_ora=None, examined=False, source_ref=None, data_fonte=None, note="data letta solo in un estratto")
        s["questions"] = [q("q1", "Quando è stata ricevuta la prima richiesta?", "r1e1")]
        self.assertValid(s)

    # Stato membro
    def test_state_clue_and_names(self):
        s = no_data(base())
        s["stato_membro"].update(status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        self.assertValid(s)
        s = partial(base()); s["stato_membro"].update(value=None, status="DA_CONFERMARE", note="indizio sulla sede")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante sui diritti"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quali richieste degli interessati vuoi inserire nel registro?", "richieste"),
                          q("q2", "In quale Stato membro opera il soggetto?", "stato_membro"),
                          q("q3", "Quando è stata ricevuta la prima richiesta?", "ricezione")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale richiesta?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"].append(q("q4", "Qual è il diritto dichiarato?", "richieste"))
        self.assertRejected(s, "massimo 3 domande")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il diritto dichiarato per la prima richiesta?", "r1.diritto")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_reception_date_unknown_alias_question(self):
        s = base(); no_date(s, "r1"); no_date(s, "r2")
        ev(s, "r1e2").update(data_ora=None, quando_dichiarato="alcune settimane dopo, come dichiarato")
        ev(s, "r2e2").update(data_ora=None, quando_dichiarato="pochi giorni dopo, come dichiarato")
        s["documenti"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna data di ricezione nota per le richieste dichiarate"
        s["questions"] = [q("q1", "Quando è stata ricevuta la prima richiesta?", "r1e1")]
        self.assertValid(s)
        s["questions"] = []
        self.assertRejected(s, "richiede almeno una domanda")
        s["outcome"], s["outcome_reason"] = "PARZIALE", "date di ricezione non note"
        s["questions"] = [q("q1", "Quando è stata ricevuta la prima richiesta?", "r1e1")]
        self.assertRejected(s, "incompatibile")

    def test_partial_when_some_dates_known(self):
        s = partial(base()); no_date(s, "r2")
        ev(s, "r2e2").update(data_ora=None, quando_dichiarato="pochi giorni dopo, come dichiarato")
        s["questions"] = [q("q1", "Quando è stata ricevuta la seconda richiesta?", "r2e1")]
        self.assertValid(s)

    def test_referrals_and_sources(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-data-subject-rights"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-garante-proceedings/SKILL.md"
        self.assertRejected(s, "solo testo")
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        for k in vdr.OPERATIONAL:
            s[k] = []
        s["termini"] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill su ambito e ruoli"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")

    def test_blocked_by_data_and_sources(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = base(); s["richieste"] = []; s["termini"] = []; s["documenti"] = []
        s["outcome"], s["outcome_reason"] = "PARZIALE", "nessuna richiesta inserita nel registro"
        self.assertRejected(s, "nessuna richiesta dichiarata")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        term(s, "t1").update(origine="dichiarato_utente", fonte_id=None, riferimento_fonte=None, status="DICHIARATO",
                             note="l'utente dichiara nel messaggio del 2026-12-11 che il termine è indicato nel documento della procedura, non fornito")
        self.assertValid(s)

    def test_partial_and_complete(self):
        s = partial(base()); self.assertRejected(s, "l'esito è COMPLETO")
        for label, mut in (
            ("data aperta", lambda s: (no_date(s, "r2"), s["questions"].append(q("q1", "Quando è stata ricevuta la seconda richiesta?", "r2e1")))),
            ("esito aperto", lambda s: missing(rich(s)["esito"])),
            ("termine assente", lambda s: s["termini"].pop()),
            ("termine aperto", lambda s: term(s, "t2").update(status="MANCANTE", termine_testo=None, note=None)),
            ("documento non fornito", lambda s: s["documenti"].append({**copy.deepcopy(s["documenti"][0]), "id": "d2", "fornito": False, "copertura": None, "status": "DICHIARATO",
                                                                      "examined": False, "source_ref": None, "data_fonte": None, "note": "documento citato e non fornito"})),
            ("fonte", lambda s: s["fonti_da_consultare"][2].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "è fondata?", "reason": "l'utente chiede una valutazione: rifiutata"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["richieste"][1]["id"] = "r1"
        self.assertRejected(s, "duplicato")
        s = base(); s["documenti"].append(copy.deepcopy(s["documenti"][0]))
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
