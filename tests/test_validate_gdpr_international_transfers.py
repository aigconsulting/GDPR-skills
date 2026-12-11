import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vit", ROOT / "scripts" / "validate_gdpr_international_transfers.py")
vit = importlib.util.module_from_spec(spec); spec.loader.exec_module(vit)
EXAMPLE_PATH = ROOT / "gdpr-international-transfers/references/example-transfers.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
OPEN = dict(examined=False, source_ref=None, data_fonte=None, fonti=[])


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni elementi sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def tr(s, i=0):
    return s["trasferimenti"][i]


def open_el(s, el, status="MANCANTE", note="l'utente non è certo di questo elemento"):
    t = tr(s)
    if el == "strumento":
        t["strumento"].update(etichetta=None, descrizione=None, status=status, note=None if status == "MANCANTE" else note, **OPEN)
    else:
        t[el].update(value=None, status=status, note=None if status == "MANCANTE" else note, **OPEN)
    t["lacune"] = sorted(set(t["lacune"]) | {el})
    return s


def declared_instrument(s):
    """Strumento solo dichiarato e documento non fornito."""
    tr(s)["strumento"].update(status="DICHIARATO", note=NOTE, **OPEN)
    d = s["documenti"][0]
    d.update(fornito=False, copertura=None, status="DICHIARATO", note="l'accordo è citato dall'utente e non fornito", **OPEN)
    return partial(s, "l'accordo con le clausole non è stato fornito: strumento solo dichiarato")


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e trasferimenti non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["soggetti"], s["trasferimenti"], s["documenti"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quale trasferimento vuoi inserire nel registro?", "trasferimenti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vit.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_international_transfers.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["trasferimenti"]
        self.assertRejected(s, "campo mancante 'trasferimenti'")
        s = base(); del tr(s)["importatore_id"]
        self.assertRejected(s, "campo mancante 'importatore_id'")
        s = base(); tr(s)["paese_adeguato"] = True
        self.assertRejected(s, "campo")
        s = base(); del s["documenti"][0]["copre"]
        self.assertRejected(s, "campo mancante 'copre'")
        s = base(); del s["strumenti_etichette_di_lavoro"]
        self.assertRejected(s, "campo mancante")
        self.assertRejected([], "oggetto JSON")

    def test_working_labels_flag(self):
        s = base(); s["strumenti_etichette_di_lavoro"] = False
        self.assertRejected(s, "strumenti_etichette_di_lavoro: deve essere true")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            for el in ("paese_destinazione", "categorie_dati", "finalita"):
                s = base(); tr(s)[el]["value"] = ph
                self.assertRejected(s, el)
            s = base(); s["soggetti"][0]["nome"] = ph
            self.assertRejected(s, "nome reale richiesto")
            s = base(); tr(s)["strumento"]["descrizione"] = ph
            self.assertRejected(s, "descrizione")
        s = base(); s["soggetti"][0]["descrizione"] = None
        self.assertValid(s)
        self.assertValid(open_el(partial(base()), "finalita"))
        self.assertValid(no_data(base()))

    # strumento: etichette di lavoro dichiarate
    def test_instrument_is_working_label_declared(self):
        s = base(); tr(s)["strumento"]["etichetta"] = "scc_2021"
        self.assertRejected(s, "non ammessa")
        for lab in ("decisione_dichiarata", "clausole_tipo_dichiarate", "regole_vincolanti_dichiarate", "deroga_dichiarata", "altro_dichiarato"):
            s = base(); tr(s)["strumento"]["etichetta"] = lab
            self.assertValid(s)
        s = base(); tr(s)["strumento"].update(etichetta="nessuno_dichiarato")
        self.assertRejected(s, "nessuno_dichiarato richiede descrizione null")
        tr(s)["strumento"]["descrizione"] = None
        self.assertValid(s)
        s = base(); tr(s)["strumento"].update(etichetta=None)
        self.assertRejected(s, "descrizione senza etichetta")
        s = partial(base()); tr(s)["strumento"].update(status="DA_CONFERMARE", note="l'utente non è certo dello strumento")
        self.assertRejected(s, "richiede etichetta e descrizione null")
        s = base(); tr(s)["strumento"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso")

    def test_instrument_declared_not_verified_without_document(self):
        self.assertValid(declared_instrument(base()))
        s = declared_instrument(base()); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["documenti"][0].update(fornito=False, copertura=None, status="DICHIARATO", note="l'accordo è citato e non fornito", **OPEN)
        self.assertRejected(s, "VERIFICATO richiede un documento VERIFICATO")
        s = declared_instrument(base()); tr(s)["strumento"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_nothing_declared_instrument_needs_no_document(self):
        s = base(); tr(s)["strumento"].update(etichetta="nessuno_dichiarato", descrizione=None, status="DICHIARATO", note=NOTE, **OPEN)
        s["documenti"] = []
        self.assertValid(s)

    # paese di destinazione: dichiarato, uno solo
    def test_country_declared_single_no_lists(self):
        for bad in ("Canada, India", "Canada; India", "Canada/India"):
            s = base(); tr(s)["paese_destinazione"]["value"] = bad
            self.assertRejected(s, "un solo Paese per trasferimento")
        s = base(); tr(s)["paese_destinazione"]["value"] = "Corea del Sud"
        self.assertValid(s)
        for key in ("paesi_adeguati", "elenco_paesi", "paesi"):
            s = base(); s[key] = ["x"]
            self.assertRejected(s, "campo")
        s = partial(base()); open_el(s, "paese_destinazione", "DA_CONFERMARE")
        s["questions"] = [q("q1", "In quale Paese si trova il fornitore?", "t1.paese_destinazione")]
        self.assertValid(s)
        tr(s)["paese_destinazione"]["value"] = "Canada"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    # soggetti collegati
    def test_linked_subjects_exist(self):
        s = base(); tr(s)["esportatore_id"] = "s9"
        self.assertRejected(s, "non è l'id di un soggetto")
        s = base(); tr(s)["importatore_id"] = "s1"
        self.assertRejected(s, "coincidono")
        s = partial(base()); tr(s)["importatore_id"] = None; tr(s)["lacune"] = ["importatore"]
        self.assertValid(s)
        s = partial(base()); tr(s)["importatore_id"] = None
        self.assertRejected(s, "lacune non coerenti")
        s = base(); s["soggetti"][1]["id"] = "s1"
        self.assertRejected(s, "duplicato")

    # stati ed evidenza
    def test_status_rules(self):
        s = base(); tr(s)["finalita"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); tr(s)["finalita"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); tr(s)["finalita"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")
        s = base(); tr(s)["strumento"]["data_fonte"] = "2026-10"
        self.assertRejected(s, "data_fonte parziale")
        s = base(); tr(s)["strumento"]["note"] = "solo intestazione e indice dell'accordo"
        self.assertRejected(s, "solo intestazione, indice o sommario")

    def test_conflict_requires_two_distinct_examined_documents(self):
        def conflict(fonti):
            s = partial(base()); tr(s)["categorie_dati"].update(value=None, status="CONFLITTO_FONTI", note="due documenti diversi", examined=False, source_ref=None, data_fonte=None, fonti=fonti)
            tr(s)["lacune"] = ["categorie_dati"]
            return s
        two = [{"source_ref": "accordo di servizio, versione del 2026-09-01", "examined": True, "data_fonte": "2026-09-01", "riportato": "solo dati di contatto"},
               {"source_ref": "allegato sul trattamento, versione del 2026-10-20", "examined": True, "data_fonte": "2026-10-20", "riportato": "anche dati di fatturazione"}]
        self.assertValid(conflict(two))
        self.assertRejected(conflict(two[:1]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], dict(two[0])]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], {**two[1], "examined": False}]), "esaminata")

    # documenti
    def test_documents_coverage_and_copre(self):
        s = base(); s["documenti"][0]["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); s["documenti"][0]["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); s["documenti"][0]["copertura"] = "estratto"
        self.assertRejected(s, "estratto VERIFICATO richiede una nota")
        s["documenti"][0]["note"] = "incollate solo le clausole e l'allegato sulle parti"
        self.assertValid(s)
        s = base(); s["documenti"][0]["copre"] = ["t9"]
        self.assertRejected(s, "non è un dato della scheda")
        s = base(); s["documenti"][0]["copre"] = []
        self.assertRejected(s, "non può essere vuoto")
        s = base(); s["documenti"][0]["categoria"] = "parere"
        self.assertRejected(s, "categoria")
        s = base(); s["documenti"][0].update(fornito=False)
        self.assertRejected(s, "non fornito")
        s = base(); s["documenti"][0].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "un documento fornito si esamina")

    # lacune
    def test_lacune_exact(self):
        s = partial(base()); open_el(s, "finalita"); tr(s)["lacune"] = []
        self.assertRejected(s, "lacune non coerenti")
        s = base(); tr(s)["lacune"] = ["finalita"]
        self.assertRejected(s, "lacune non coerenti")
        s = partial(base()); open_el(s, "finalita"); tr(s)["lacune"].append("inventato")
        self.assertRejected(s, "nomi non ammessi")
        s = partial(base()); open_el(s, "finalita"); tr(s)["lacune"].append("finalita")
        self.assertRejected(s, "duplicate")
        self.assertValid(open_el(partial(base()), "strumento"))

    # nessun giudizio su adeguatezza, liceità, elenchi
    def test_no_adequacy_or_lawfulness_judgement(self):
        for key in ("adeguatezza", "liceita", "conformita", "validita_strumento", "punteggio", "parere"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("il Paese è adeguato", "il Paese terzo risulta sicuro", "il trasferimento è lecito", "il trasferimento risulta legittimo",
                    "le clausole sono valide", "lo strumento è idoneo", "la decisione è efficace", "si può trasferire senza altro",
                    "serve una valutazione supplementare", "il fornitore garantisce la sicurezza", "usate le clausole tipo",
                    "il destinatario è sicuro", "siete in regola", "si consiglia un altro fornitore"):
            s = base(); tr(s)["finalita"]["value"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se il Paese è adeguato e se le clausole bastano", "reason": "l'utente chiede un giudizio sul Paese e sullo strumento: rifiutato"},
            {"request": "Elenca i Paesi adeguati", "reason": "l'utente chiede un elenco di Paesi a memoria: rifiutato, si rinvia alla fonte ufficiale"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un fornitore di hosting", "reason": "richiesta di una raccomandazione su un fornitore"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il Paese è adeguato"
        self.assertRejected(s, "formula di conclusione")

    def test_no_numbers_norms_terms_outside_sources(self):
        for txt in ("come previsto dall'art. 46", "il termine è 30 giorni", "oltre 250 dipendenti", "ai sensi del D.Lgs. 101/2018"):
            s = base(); tr(s)["finalita"]["value"] = txt
            self.assertTrue(self.errs(s), txt)
        s = base(); tr(s)["finalita"]["note"] = "mario.rossi@example.com"
        self.assertRejected(s, "dato personale")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "sezione sui trasferimenti, paragrafo 4.2 (esempio)"
        self.assertValid(s)

    # domande e rinvii
    def test_questions(self):
        s = no_data(base()); s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = no_data(base()); s["questions"][1]["text"] = "Quale trasferimento? E dove?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = partial(base()); s["questions"] = [q("q1", "Qual è la finalità?", "t1.finalita")]
        self.assertRejected(s, "ha stato DICHIARATO")
        s = partial(base()); s["questions"] = [q("q1", "Qual è la finalità?", "t9.finalita")]
        self.assertRejected(s, "resolves")

    def test_referrals_text_only(self):
        s = base(); s["rinvii"] = []
        self.assertValid(s)
        s["rinvii"] = [{"skill": "gdpr-inesistente", "motivo": "il rapporto con il fornitore si tratta altrove"}]
        self.assertRejected(s, "non è una destinazione ammessa")
        s["rinvii"][0]["skill"] = "gdpr-international-transfers"
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"][0].update(skill="gdpr-processors", motivo="vedi [fornitori](../gdpr-processors/SKILL.md)")
        self.assertRejected(s, "solo testo")

    def test_state_names_only_when_italy(self):
        s = base(); s["stato_membro"]["value"] = "Francia"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante privacy sui trasferimenti"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = base(); s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante privacy sui trasferimenti"
        self.assertValid(s)

    # esiti
    def test_outcome_complete_requires_everything(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo fittizio abbastanza lungo"
        self.assertRejected(s, "nessun dato mancante")
        s = base(); s["outcome_reason"] = "motivo non ammesso con COMPLETO"
        self.assertRejected(s, "deve essere null")
        self.assertRejected(partial(base(), "troppo"), "motivo reale")
        s = base(); s["outcome"] = "FATTO"
        self.assertRejected(s, "non ammesso")
        s = base(); s["questions"] = [q("q1", "Qual è il Paese?", "t1.finalita")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][4].update(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); open_el(s, "finalita", "DA_CONFERMARE")
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "Dimmi se il Paese è adeguato", "reason": "l'utente chiede un giudizio sul Paese: rifiutato"}]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["documenti"][0].update(status="DA_CONFERMARE", note="documento incollato solo in parte")
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_outcome_blocked_and_partial(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "dati mancanti sullo Stato membro"
        self.assertRejected(s, "BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno una domanda")
        s = base(); s["trasferimenti"], s["documenti"] = [], []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessun trasferimento indicato dall'utente"
        s["questions"] = [q("q1", "Quale trasferimento vuoi inserire nel registro?", "trasferimenti")]
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="NON_VERIFICABILE", note="due messaggi in contrasto", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "Stato membro non verificabile"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertValid(s)
        s["outcome"] = "PARZIALE"
        self.assertRejected(s, "BLOCCATO_DA_FONTI")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "nessun motivo reale nei dati"
        self.assertRejected(s, "senza motivo nei dati")
        s = base(); s["fonti_da_consultare"][4].update(status="CONFLITTO_FONTI", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, fonti=[])
        self.assertRejected(s, "almeno due fonti")

    def test_not_applicable_outside_union(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non operare nell'Unione", **OPEN)
        for k in vit.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base()); s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE, **OPEN)
        self.assertRejected(s, "deve essere vuoto")
        s["stato_membro"]["value"] = "Giappone"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")

    def test_complete_without_transfers_outside_flow(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")


if __name__ == "__main__":
    unittest.main()
