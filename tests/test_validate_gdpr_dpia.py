import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgd", ROOT / "scripts" / "validate_gdpr_dpia.py")
vgd = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgd)
EXAMPLE_PATH = ROOT / "gdpr-dpia/references/example-dpia.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    if "value" in o:
        o["value"] = None
    o.update(kw)
    return o


def partial(s, reason="alcuni elementi della valutazione sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def by_id(s, coll, i):
    return next(x for x in s[coll] if x["id"] == i)


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e trattamento non indicati dall'utente"
    missing(s["stato_membro"]); missing(s["ruolo"])
    for k in vgd.TRATT_FACTS:
        missing(s["trattamento"][k])
    for k in ("rischi", "misure", "consultazioni", "evidenze", "fonti_da_consultare", "rinvii"):
        s[k] = []
    s["questions"] = [q("q1", "In quale Stato membro opera il titolare?", "stato_membro"),
                      q("q2", "Quale trattamento vuoi valutare?", "descrizione"),
                      q("q3", "Per quale finalità si tratta il dato?", "finalita")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vgd.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_dpia.py"), str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_dpia.py"), str(ROOT / "nonexistent.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["rischi"]
        self.assertRejected(s, "campo mancante 'rischi'")
        s = base(); del s["trattamento"]["portata"]
        self.assertRejected(s, "campo mancante 'portata'")
        s = base(); s["trattamento"]["rischio_residuo"] = {}
        self.assertRejected(s, "campo sconosciuto 'rischio_residuo'")
        s = base(); del s["rischi"][0]["valutazione_dichiarata"]
        self.assertRejected(s, "campo mancante 'valutazione_dichiarata'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["trattamento"]["mezzi"]["value"] = ph
            self.assertRejected(s, "mezzi: usare null")
            s = base(); s["rischi"][0]["valutazione_dichiarata"] = ph
            self.assertRejected(s, "valutazione_dichiarata")
        self.assertValid(no_data(base()))

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["trattamento"]["mezzi"]["value"] = "app"
        self.assertValid(s)
        s = base(); s["rischi"][1]["descrizione"] = "perdita dei dati"
        self.assertValid(s)

    def test_optional_fields_accept_null(self):
        s = base(); s["trattamento"]["mezzi"]["note"] = None
        s["trattamento"]["mezzi"].update(status="VERIFICATO", examined=True, source_ref="scheda tecnica (esempio)", data_fonte="2026-12-01")
        self.assertValid(s)
        s = base(); s["trattamento"]["mezzi"]["note"] = "n.d."
        self.assertRejected(s, "note")
        s = base(); s["consultazioni"][0]["data"] = None
        self.assertValid(s)
        s = base(); s["consultazioni"][0]["data"] = "20 novembre"
        self.assertRejected(s, "data")

    def test_partial_dates_accepted(self):
        for d in ("2026", "2026-11", "2026-11-20"):
            s = base(); s["consultazioni"][0]["data"] = d
            self.assertValid(s)

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["trattamento"]["mezzi"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["trattamento"]["mezzi"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["rischi"][0]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["misure"][0]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); s["trattamento"]["descrizione"]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["trattamento"]["descrizione"]["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); s["trattamento"]["descrizione"]["data_fonte"] = "2026-12"
        self.assertRejected(s, "data completa")

    def test_dichiarato_needs_note_and_no_examined_source(self):
        s = base(); s["trattamento"]["finalita"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["trattamento"]["finalita"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["trattamento"]["finalita"]["data_fonte"] = "2026-12-10"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_chat_declaration_and_received_document_never_verified(self):
        s = base(); s["trattamento"]["finalita"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); d = s["trattamento"]["descrizione"]
        d.update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'utente dice di aver letto la descrizione, non fornita")
        self.assertValid(s)

    def test_missing_is_null_not_value(self):
        s = partial(base()); s["trattamento"]["mezzi"].update(status="MANCANTE", note=None)
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); missing(s["trattamento"]["mezzi"])
        s["questions"] = [q("q1", "Quali mezzi tecnici usa il trattamento?", "mezzi")]
        self.assertValid(s)
        s = base(); s["trattamento"]["mezzi"]["value"] = None
        self.assertRejected(s, "richiede il dato")

    def test_da_confermare_needs_note_and_null(self):
        s = partial(base()); missing(s["trattamento"]["mezzi"], status="DA_CONFERMARE")
        s["questions"] = [q("q1", "Quali mezzi tecnici usa il trattamento?", "mezzi")]
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["trattamento"]["mezzi"]["note"] = "l'utente non è certo del fornitore"
        self.assertValid(s)
        s["trattamento"]["mezzi"]["value"] = "app"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "due documenti descrivono il trattamento in modo diverso"
            missing(s["trattamento"]["descrizione"], status="CONFLITTO_FONTI", fonti=[
                {"source_ref": "scheda A", "examined": True, "data_fonte": "2026-12-09", "riportato": "prenotazioni online"},
                {"source_ref": "registro B", "examined": True, "data_fonte": "2026-12-08", "riportato": "gestione dell'archivio cartaceo"}])
            s["questions"] = [q("q1", "Quale documento descrive il trattamento valutato?", "descrizione")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); s["trattamento"]["descrizione"]["fonti"] = s["trattamento"]["descrizione"]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["trattamento"]["descrizione"]["fonti"][1]["source_ref"] = "scheda A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["trattamento"]["descrizione"]["fonti"][0]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = base(); s["trattamento"]["mezzi"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-12-10", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    def test_index_only_and_message_date(self):
        s = base(); s["trattamento"]["descrizione"]["note"] = "esaminati solo intestazione e indice del documento"
        self.assertRejected(s, "intestazione, indice o sommario")
        s = base(); d = s["trattamento"]["descrizione"]
        d.update(data_fonte="2026-12-11", source_ref="descrizione incollata nel messaggio del 2026-12-11")
        self.assertRejected(s, "data del messaggio")
        d.update(data_fonte="2026-12-04", source_ref="descrizione versione del 2026-12-04, messaggio del 2026-12-11")
        self.assertValid(s)

    # rischi: dichiarati o PROPOSTA a valori null
    def test_proposed_risk_has_null_values(self):
        s = base(); by_id(s, "rischi", "r2")["valutazione_dichiarata"] = "alto"
        self.assertRejected(s, "PROPOSTA richiede valutazione_dichiarata null")
        s = base(); by_id(s, "rischi", "r2")["note"] = None
        self.assertRejected(s, "PROPOSTA richiede una nota")
        s = base(); by_id(s, "rischi", "r2").update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato PROPOSTA")

    def test_declared_assessment_only_if_known_and_attributed(self):
        s = partial(base()); r = by_id(s, "rischi", "r1")
        r.update(status="DA_CONFERMARE", note="l'utente non è certo di chi abbia fatto la valutazione")
        self.assertRejected(s, "valutazione_dichiarata solo con VERIFICATO o DICHIARATO")
        r["valutazione_dichiarata"] = None
        self.assertValid(s)
        s = base(); by_id(s, "rischi", "r1")["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); by_id(s, "rischi", "r1")["valutazione_dichiarata"] = "4 su 5"
        self.assertRejected(s, "cifre nel testo descrittivo")

    def test_declared_voice_may_carry_the_users_wording(self):
        """Le parole dichiarate di chi ha valutato non sono conclusioni della skill; fuori da quei campi sì."""
        s = base(); by_id(s, "rischi", "r1")["valutazione_dichiarata"] = "rischio residuo accettabile secondo il DPO"
        self.assertValid(s)
        s = base(); by_id(s, "rischi", "r1")["note"] = "il rischio residuo è accettabile"
        self.assertRejected(s, "formula di conclusione")
        s = base(); by_id(s, "consultazioni", "c1")["esito_dichiarato"] = "parere favorevole del DPO, secondo l'utente"
        self.assertValid(s)
        s = base(); by_id(s, "consultazioni", "c1")["descrizione"] = "parere favorevole del DPO"
        self.assertRejected(s, "formula di conclusione")

    def test_personal_data_also_checked_in_declared_voice(self):
        s = base(); by_id(s, "rischi", "r1")["valutazione_dichiarata"] = "valutazione di mario.rossi@azienda.example"
        self.assertRejected(s, "indirizzo email")
        s = base(); by_id(s, "consultazioni", "c1")["esito_dichiarato"] = "telefono 333 1234567"
        self.assertRejected(s, "numero di telefono")

    # misure
    def test_measures_reference_existing_risks(self):
        s = base(); by_id(s, "misure", "m1")["rischio_ids"] = ["r9"]
        self.assertRejected(s, "non è l'id di un rischio")
        s = base(); by_id(s, "misure", "m1")["rischio_ids"] = []
        self.assertValid(s)
        s = base(); by_id(s, "misure", "m1")["rischio_ids"] = "r1"
        self.assertRejected(s, "rischio_ids deve essere un elenco")

    def test_measures_only_declared_or_read(self):
        s = partial(base()); by_id(s, "misure", "m1").update(status="DA_CONFERMARE", note="l'utente non è certo che sia attiva")
        self.assertValid(partial(s))
        s = base(); by_id(s, "misure", "m1")["descrizione"] = "misura efficace contro gli accessi"
        self.assertRejected(s, "formula di conclusione")
        s = base(); by_id(s, "misure", "m1")["descrizione"] = "le misure sono adeguate"
        self.assertRejected(s, "formula di conclusione")

    # consultazioni
    def test_consultation_rules(self):
        s = base(); by_id(s, "consultazioni", "c1")["tipo"] = "giornale"
        self.assertRejected(s, "tipo 'giornale' non ammesso")
        s = partial(base()); c = by_id(s, "consultazioni", "c1")
        c.update(status="DA_CONFERMARE", note="l'utente non è certo che sia avvenuta")
        self.assertRejected(s, "data ed esito_dichiarato solo con VERIFICATO o DICHIARATO")
        c.update(data=None, esito_dichiarato=None)
        self.assertValid(s)
        s = base(); by_id(s, "consultazioni", "c1")["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")

    def test_proposed_consultation_rules(self):
        s = partial(base())
        s["consultazioni"].append({"id": "c2", "tipo": "interessati", "descrizione": "eventuale consultazione dei rappresentanti degli interessati",
                                   "data": None, "esito_dichiarato": None, "status": "PROPOSTA", "note": "promemoria neutro da riscontrare con il titolare",
                                   "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertValid(s)
        s["consultazioni"][1]["tipo"] = "autorita_controllo"
        self.assertRejected(s, "non è proposta dalla skill")
        s["consultazioni"][1].update(tipo="dpo", note=None)
        self.assertRejected(s, "PROPOSTA richiede una nota")

    def test_authority_consultation_declared_is_accepted(self):
        s = base()
        s["consultazioni"].append({"id": "c2", "tipo": "autorita_controllo", "descrizione": "consultazione dell'autorità già avviata, dichiarata dall'utente",
                                   "data": None, "esito_dichiarato": None, "status": "DICHIARATO", "note": NOTE,
                                   "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertValid(s)

    # nessuna conclusione
    def test_no_conclusion_fields(self):
        for key in ("rischio_residuo", "dpia_necessaria", "esito_dpia", "obbligatorieta", "consultazione_dovuta", "parere", "conformita"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        s = base(); s["rischi"][0]["rischio_elevato"] = True
        self.assertRejected(s, "campo di conclusione")

    def test_no_obligation_or_residual_risk_or_opinion_phrases(self):
        for txt in ("la DPIA è obbligatoria", "la dpia risulta necessaria", "non serve una DPIA", "è necessaria una valutazione d'impatto",
                    "il rischio residuo è basso", "il rischio residuo resta accettabile", "i rischi sono ridotti", "il trattamento presenta un rischio elevato",
                    "la consultazione preventiva è dovuta", "parere favorevole alla prosecuzione", "il trattamento è a rischio alto e va fatta la dpia"):
            s = base(); s["trattamento"]["finalita"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_no_guarantees_amounts_advice(self):
        for txt in ("le misure sono sufficienti", "siete in regola", "sanzione fino a molti euro", "si consiglia di consultare l'autorità",
                    "dovete coinvolgere il DPO", "il 40% degli assistiti"):
            s = base(); s["trattamento"]["finalita"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo sulla valutazione d'impatto, comma 1 (esempio)"
        self.assertValid(s)
        for txt in ("art. 35 del regolamento", "articolo 35", "paragrafo 3 delle linee guida"):
            s = base(); s["trattamento"]["finalita"]["note"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][2]["descrizione"] = "elenchi dell'autorità, art. 35"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    def test_neutral_refusal_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se serve la DPIA e se il rischio residuo è accettabile", "reason": "l'utente chiede una valutazione sull'obbligatorietà della valutazione d'impatto e sul rischio residuo: rifiutata"},
            {"request": "Scrivi il parere del DPO", "reason": "l'utente chiede la redazione di un parere: rifiutata"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software di analisi", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il rischio residuo è basso"
        self.assertRejected(s, "formula di conclusione")

    def test_no_personal_data_of_natural_persons(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["trattamento"]["finalita"]["note"] = txt
            self.assertRejected(s, what)

    def test_scale_has_no_figures(self):
        s = base(); s["trattamento"]["portata"]["value"] = "circa 5000 assistiti"
        self.assertRejected(s, "cifre nel testo descrittivo")
        s = base(); s["trattamento"]["portata"]["value"] = "molte migliaia di assistiti"
        self.assertValid(s)

    # ruolo e Stato membro
    def test_role_values(self):
        s = base(); s["ruolo"]["value"] = "contitolare"
        self.assertRejected(s, "value 'contitolare' non ammesso")
        s = partial(base()); missing(s["ruolo"], status="DA_CONFERMARE", note="gestione condivisa descritta dall'utente")
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "serve il rinvio testuale a gdpr-scope-roles")
        s["rinvii"].append({"skill": "gdpr-scope-roles", "motivo": "il ruolo non è chiaro e va chiarito con la skill su ambito e ruoli"})
        self.assertValid(s)

    def test_state_clue_and_italian_names(self):
        s = base(); missing(s["stato_membro"], status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il titolare?", "stato_membro")]
        s["fonti_da_consultare"][3]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][3]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        s["fonti_da_consultare"][2]["descrizione"] = "pagina del Garante sugli elenchi"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][2]["descrizione"] = "elenchi dell'autorità di controllo competente"
        self.assertValid(s)

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quale trattamento vuoi valutare?", "descrizione"),
                          q("q2", "In quale Stato membro opera il titolare?", "stato_membro"),
                          q("q3", "Per quale finalità si tratta il dato?", "finalita")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    # domande
    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale trattamento?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"].append(q("q4", "Quali mezzi usa il trattamento?", "mezzi"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = partial(base()); s["questions"] = [q("q1", "Qual è la finalità del trattamento?", "finalita")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_question_on_proposed_risk_rejected(self):
        s = partial(base()); s["questions"] = [q("q1", "Il rischio proposto è pertinente?", "r2")]
        self.assertRejected(s, "ha stato PROPOSTA")

    def test_referrals_only_to_existing_names(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-dpia"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-security/SKILL.md"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-ropa"
        self.assertValid(s)

    # fonti
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = partial(base()); f = s["fonti_da_consultare"][2]
        f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "riferimento_fonte solo per una fonte con stato VERIFICATO")
        f["riferimento_fonte"] = None
        self.assertValid(s)

    # evidenze
    def test_evidence_rules(self):
        s = base(); by_id(s, "evidenze", "v1").update(fornito=False)
        self.assertRejected(s, "documento non fornito")
        s = partial(base()); by_id(s, "evidenze", "v1").update(fornito=True, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = base(); by_id(s, "evidenze", "v2")["status"] = "DICHIARATO"
        self.assertRejected(s, "'proposto' è solo PROPOSTA")
        s = base(); by_id(s, "evidenze", "v1")["categoria"] = "gossip"
        self.assertRejected(s, "categoria 'gossip' non ammessa")

    def test_dpo_document_declared_not_provided_is_partial(self):
        """Un documento del DPO citato ma non fornito è DICHIARATO con `fornito` false, mai VERIFICATO: la scheda resta PARZIALE."""
        s = base()
        s["evidenze"].append({"id": "v3", "categoria": "valutazione_dpo", "descrizione": "documento del responsabile della protezione dei dati",
                              "origine": "dichiarato_utente", "fornito": False, "status": "DICHIARATO", "note": "documento citato dall'utente il 2026-12-11, non fornito",
                              "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(partial(s, "il documento del responsabile della protezione dei dati non è stato fornito"))

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        for k in vgd.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill su ambito e ruoli"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base(), "nessuna attività nell'Unione"); missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        self.assertRejected(s, "deve essere vuoto")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "servono almeno 3 domande")
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "il trattamento non è descritto"
        missing(s["trattamento"]["descrizione"]); s["questions"] = [q("q1", "Quale trattamento vuoi valutare?", "descrizione")]
        self.assertRejected(s, "trattamento non descritto")

    def test_blocked_by_sources(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "testo non reperibile"
        self.assertRejected(s, "incompatibile")

    def test_partial_when_perimeter_known(self):
        s = partial(base()); missing(s["ruolo"])
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertValid(s)
        s = partial(base()); s["questions"] = []
        self.assertRejected(s, "l'esito è COMPLETO")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "ruolo non noto e tutto il resto sì"
        missing(s["ruolo"]); s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "senza motivo nei dati")

    def test_complete_requirements(self):
        self.assertValid(base())
        for label, mut in (
            ("ruolo", lambda s: missing(s["ruolo"])),
            ("mezzi", lambda s: missing(s["trattamento"]["mezzi"])),
            ("rischi", lambda s: s.__setitem__("rischi", [by_id(s, "rischi", "r2")])),
            ("misure", lambda s: s.__setitem__("misure", [])),
            ("consultazione aperta", lambda s: by_id(s, "consultazioni", "c1").update(status="DA_CONFERMARE", data=None, esito_dichiarato=None, note="non certa")),
            ("nessuna consultazione", lambda s: s.__setitem__("consultazioni", [])),
            ("evidenze", lambda s: s.__setitem__("evidenze", [])),
            ("fonte", lambda s: by_id(s, "fonti_da_consultare", "f2").update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "serve la DPIA?", "reason": "l'utente chiede una valutazione: rifiutata"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = partial(base(), "")
        self.assertRejected(s, "outcome_reason")

    def test_outcome_vocabulary(self):
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["misure"].append(copy.deepcopy(s["misure"][0]))
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
