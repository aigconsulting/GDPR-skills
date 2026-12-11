import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vlb", ROOT / "scripts" / "validate_gdpr_lawful_basis.py")
vlb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vlb)
EXAMPLE_PATH = ROOT / "gdpr-lawful-basis/references/example-lawful-basis.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    o["value"] = None
    o.update(kw)
    return o


def partial(s, reason="alcuni elementi della scheda sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def gap(s, el, status="MANCANTE", ti=0, **kw):
    t = s["trattamenti"][ti]
    missing(t[el], status=status, **kw)
    t["lacune"] = sorted(set(t["lacune"]) | {el})
    return s


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e trattamenti non indicati dall'utente"
    missing(s["stato_membro"])
    s["trattamenti"], s["documenti"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quali trattamenti vuoi inserire nella scheda?", "trattamenti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vlb.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_lawful_basis.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["documenti"]
        self.assertRejected(s, "campo mancante 'documenti'")
        s = base(); del s["trattamenti"][0]["base_dichiarata"]
        self.assertRejected(s, "campo mancante 'base_dichiarata'")
        s = base(); s["trattamenti"][0]["base_consigliata"] = "consenso"
        self.assertRejected(s, "campo sconosciuto 'base_consigliata'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["trattamenti"][0]["finalita"]["value"] = ph
            self.assertRejected(s, "finalita: usare null")
            s = base(); s["trattamenti"][0]["nome"] = ph
            self.assertRejected(s, "nome reale richiesto")
        self.assertValid(no_data(base()))

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["trattamenti"][0]["finalita"]["value"] = "paghe"
        self.assertValid(s)
        s = base(); s["trattamenti"][1]["condizioni_dichiarate"]["value"] = "iscrizione con modulo"
        self.assertValid(s)

    # base solo dichiarata
    def test_declared_basis_enum_and_null(self):
        s = base(); s["trattamenti"][0]["base_dichiarata"]["value"] = "legittimo_interesse_del_titolare"
        self.assertRejected(s, "non ammesso")
        for b in ("consenso", "contratto", "obbligo_legale", "interessi_vitali", "compito_interesse_pubblico", "interesse_legittimo", "altra_base_dichiarata"):
            s = base(); s["trattamenti"][0]["base_dichiarata"]["value"] = b
            self.assertValid(s)
        s = partial(base()); gap(s, "base_dichiarata")
        self.assertValid(s)
        s["trattamenti"][0]["base_dichiarata"]["value"] = "consenso"
        self.assertRejected(s, "MANCANTE richiede dato null")

    def test_basis_never_proposed_or_inferred(self):
        s = base(); s["trattamenti"][0]["base_dichiarata"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["trattamenti"][0]["base_dichiarata"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = partial(base()); gap(s, "base_dichiarata", "DA_CONFERMARE", note="l'utente non è certo se sia il contratto o il consenso")
        self.assertValid(s)
        s["trattamenti"][0]["base_dichiarata"]["value"] = "contratto"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s = partial(base()); gap(s, "base_dichiarata", "DA_CONFERMARE")
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")

    def test_forbidden_basis_fields(self):
        for key in ("base_giuridica", "base_consigliata", "base_proposta", "validita_consenso", "prevalenza", "bilanciamento_esito", "liceita"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
            s = base(); s["trattamenti"][0][key] = "x"
            self.assertRejected(s, "campo di conclusione")

    def test_no_validity_or_prevalence_judgements(self):
        for txt in ("il consenso è valido", "il consenso risulta invalido", "il consenso è libero e informato", "l'interesse legittimo prevale",
                    "l'interesse legittimo non prevale", "la base giuridica corretta è il contratto", "la base giuridica è il contratto",
                    "il trattamento è lecito", "il trattamento risulta illecito", "usate il consenso", "bastano le condizioni dichiarate: sono sufficienti",
                    "le condizioni sono adeguate", "siete in regola", "dovete raccogliere il consenso", "si consiglia l'interesse legittimo"):
            s = base(); s["trattamenti"][1]["condizioni_dichiarate"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = base(); s["trattamenti"][1]["condizioni_dichiarate"]["note"] = NOTE + "; modalità di raccolta riferite dall'utente"
        self.assertValid(s)

    # dati particolari
    def test_special_data_condition(self):
        s = base(); s["trattamenti"][0]["condizione_dati_particolari"]["status"] = "DICHIARATO"
        s["trattamenti"][0]["condizione_dati_particolari"]["value"] = "esplicito consenso dichiarato"
        self.assertRejected(s, "NON_APPLICABILE con value null")
        s = base(); t = s["trattamenti"][0]
        t["dati_particolari"]["value"] = True
        self.assertRejected(s, "non è NON_APPLICABILE")
        partial(s); gap(s, "condizione_dati_particolari")
        s["questions"] = [q("q1", "Quale condizione dichiara l'utente per i dati particolari del primo trattamento?", "t1.condizione_dati_particolari")]
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["dati_particolari"]["value"] = "si"
        self.assertRejected(s, "value deve essere true, false o null")

    def test_not_applicable_only_for_conditions(self):
        s = base(); s["trattamenti"][0]["finalita"].update(status="NON_APPLICABILE", value=None, examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "NON_APPLICABILE non ammesso per questo elemento")
        s = base(); s["trattamenti"][0]["condizioni_dichiarate"].update(status="NON_APPLICABILE", value=None, note=NOTE)
        self.assertValid(s)

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["trattamenti"][0]["finalita"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["stato_membro"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); s["trattamenti"][0]["finalita"]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["trattamenti"][0]["finalita"]["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); s["trattamenti"][0]["finalita"]["data_fonte"] = "2026-12"
        self.assertRejected(s, "data completa")

    def test_chat_declaration_never_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["trattamenti"][1]["base_dichiarata"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["trattamenti"][1]["base_dichiarata"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")

    def test_verified_element_needs_verified_document(self):
        s = base(); s["trattamenti"][0]["documento_ids"] = []
        self.assertRejected(s, "almeno un documento VERIFICATO")
        s = base(); s["trattamenti"][0]["documento_ids"] = ["d2"]
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["documento_ids"] = ["d9"]
        self.assertRejected(s, "non è l'id di un documento")
        s = base(); s["trattamenti"][0]["documento_ids"] = ["d1", "d1"]
        self.assertRejected(s, "duplicate")
        s = base(); s["trattamenti"][0]["documento_ids"] = "d1"
        self.assertRejected(s, "documento_ids deve essere un elenco")

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            partial(s, "due documenti riportano finalità diverse per lo stesso trattamento")
            gap(s, "finalita", "CONFLITTO_FONTI", ti=1, fonti=[
                {"source_ref": "registro A", "examined": True, "data_fonte": "2026-12-09", "riportato": "invio di comunicazioni informative"},
                {"source_ref": "modulo B", "examined": True, "data_fonte": "2026-12-08", "riportato": "invio di offerte"}])
            s["questions"] = [q("q1", "Quale documento descrive la finalità attuale della newsletter?", "t2.finalita")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); s["trattamenti"][1]["finalita"]["fonti"] = s["trattamenti"][1]["finalita"]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["trattamenti"][1]["finalita"]["fonti"][1]["source_ref"] = "registro A"
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # documenti e copertura
    def test_document_coverage(self):
        s = base(); d = s["documenti"][0]; d["copertura"] = "estratto"
        self.assertRejected(s, "VERIFICATO richiede il testo integrale")
        d["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        d["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        d["copertura"] = "parziale"
        self.assertRejected(s, "copertura 'parziale' non ammessa")
        s = base(); s["documenti"][0]["note"] = "esaminati solo intestazione e indice"
        self.assertRejected(s, "intestazione, indice o sommario")
        del s["documenti"][0]["copertura"]
        self.assertRejected(s, "campo mancante 'copertura'")

    def test_extract_or_index_document_downgrades_to_da_confermare(self):
        s = partial(base()); s["trattamenti"][0]["documento_ids"] = ["d2"]
        d = s["documenti"][0]
        d.update(copertura="estratto", status="DA_CONFERMARE", note="incollata una sola parte del registro")
        self.assertValid(s)
        d.update(copertura="solo_indice", note="incollati solo intestazione e indice")
        self.assertValid(s)
        d.update(copertura="solo_indice", status="DICHIARATO")
        self.assertRejected(s, "fornito true ma stato DICHIARATO")

    def test_document_not_provided_is_never_verified_or_covered(self):
        s = partial(base()); d = s["documenti"][1]
        d.update(fornito=False, copertura="integrale")
        self.assertRejected(s, "copertura solo per un documento fornito")
        d.update(copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="il modulo è citato dall'utente e non fornito")
        self.assertValid(s)
        d.update(status="VERIFICATO")
        self.assertRejected(s, "non fornito")
        s = base(); s["documenti"][0]["categoria"] = "contratto"
        self.assertRejected(s, "categoria 'contratto' non ammessa")

    def test_declared_document_makes_outcome_partial(self):
        s = base(); d = s["documenti"][1]
        d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="il modulo è citato e non fornito")
        s["trattamenti"][1]["documento_ids"] = ["d2"]
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        self.assertValid(partial(s))

    # nessuna norma, nessun importo
    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo sulla liceità, comma 1 (esempio)"
        self.assertValid(s)
        for txt in ("art. 6 del regolamento", "come previsto dall'articolo 9", "paragrafo 2 delle linee guida"):
            s = base(); s["trattamenti"][0]["finalita"]["note"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "testo vigente, art. 6"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    def test_no_amounts_terms_digits(self):
        for txt in ("sanzione fino a molti euro", "il 30% dei trattamenti", "conservati 24 mesi"):
            s = base(); s["trattamenti"][0]["condizioni_dichiarate"]["note"] = txt
            self.assertRejected(s, "")
        s = base(); s["trattamenti"][0]["condizioni_dichiarate"]["value"] = "dichiara 3 condizioni"
        self.assertRejected(s, "cifre nel testo descrittivo")

    def test_neutral_refusal_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi quale base giuridica usare e se il consenso è valido", "reason": "l'utente chiede di scegliere la base e una valutazione sul consenso: rifiutata"},
            {"request": "Dimmi se prevale l'interesse legittimo", "reason": "l'utente chiede una valutazione sul bilanciamento: rifiutata"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software di gestione dei consensi", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il consenso è valido"
        self.assertRejected(s, "formula di conclusione")

    def test_no_personal_data_of_natural_persons(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["trattamenti"][0]["condizioni_dichiarate"]["note"] = txt
            self.assertRejected(s, what)
        s = base(); s["trattamenti"][0]["nome"] = "ordini della Calorneta S.p.A. di Bergamo"
        self.assertValid(s)

    # Stato membro
    def test_state_clue_is_da_confermare_and_names_follow(self):
        s = no_data(base())
        missing(s["stato_membro"], status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        self.assertValid(s)
        s = partial(base()); missing(s["stato_membro"], status="DA_CONFERMARE", note="indizio sulla sede")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante sulle basi giuridiche"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quali trattamenti vuoi inserire nella scheda?", "trattamenti"),
                          q("q2", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    # domande
    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale ruolo?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"].extend([q("q3", "Qual è la finalità del primo trattamento?", "trattamenti"),
                                                     q("q4", "Qual è la base dichiarata?", "t1.base_dichiarata"),
                                                     q("q5", "Esistono dati particolari?", "t1.dati_particolari")])
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"] = s["questions"][:1]
        self.assertRejected(s, "servono almeno 2 domande")

    def test_question_on_gap_of_an_entry(self):
        s = partial(base()); gap(s, "base_dichiarata")
        s["questions"] = [q("q1", "Quale base giuridica dichiara l'utente per la gestione degli ordini?", "t1.base_dichiarata")]
        self.assertValid(s)
        s["questions"][0]["resolves"] = "t1.finalita"
        self.assertRejected(s, "ha stato VERIFICATO")

    def test_lacune_per_entry(self):
        s = partial(base()); gap(s, "base_dichiarata"); s["trattamenti"][0]["lacune"] = []
        self.assertRejected(s, "lacune non coerenti con gli stati")
        s = base(); s["trattamenti"][0]["lacune"] = ["base_dichiarata"]
        self.assertRejected(s, "lacune non coerenti con gli stati")
        s = partial(base()); gap(s, "base_dichiarata"); s["trattamenti"][0]["lacune"] = ["base_dichiarata", "base_dichiarata"]
        self.assertRejected(s, "duplicate")
        s = partial(base()); gap(s, "base_dichiarata"); s["trattamenti"][0]["lacune"] = ["base_dichiarata", "gravita"]
        self.assertRejected(s, "nomi non ammessi")

    def test_referrals(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-lawful-basis"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-notices/SKILL.md"
        self.assertRejected(s, "solo testo")

    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        for k in vlb.OPERATIONAL:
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
        s = base(); s["trattamenti"] = []; s["documenti"] = []
        s["outcome"], s["outcome_reason"] = "PARZIALE", "nessun trattamento inserito nella scheda"
        self.assertRejected(s, "nessun trattamento dichiarato")

    def test_blocked_by_sources(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "testo non reperibile"
        self.assertRejected(s, "incompatibile")

    def test_partial_and_complete(self):
        s = partial(base()); s["questions"] = []
        self.assertRejected(s, "l'esito è COMPLETO")
        self.assertValid(base())
        for label, mut in (
            ("lacuna", lambda s: gap(s, "base_dichiarata")),
            ("fonte", lambda s: s["fonti_da_consultare"][2].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "il consenso è valido?", "reason": "l'utente chiede una valutazione: rifiutata"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = partial(base(), "")
        self.assertRejected(s, "outcome_reason")
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["trattamenti"][1]["id"] = "t1"
        self.assertRejected(s, "duplicato")
        s = base(); s["documenti"][1]["id"] = "d1"
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
