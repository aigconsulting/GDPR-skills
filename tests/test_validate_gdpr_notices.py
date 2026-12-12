import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vnt", ROOT / "scripts" / "validate_gdpr_notices.py")
vnt = importlib.util.module_from_spec(spec); spec.loader.exec_module(vnt)
EXAMPLE_PATH = ROOT / "gdpr-notices/references/example-notices.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni riscontri sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def inf(s, i=0):
    return s["informative"][i]


def ris(s, eid, i=0):
    return next(r for r in inf(s, i)["riscontri"] if r["elemento_id"] == eid)


def open_ris(s, eid, status="DA_CONFERMARE", note="elemento visto solo in una parte incollata", i=0):
    r = ris(s, eid, i)
    r.update(presente=None, status=status, note=note if status != "MANCANTE" else None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    inf(s, i)["lacune"] = sorted(set(inf(s, i)["lacune"]) | {eid})
    return s


def as_extract(s, status="DA_CONFERMARE"):
    """Informativa con solo un estratto incollato: documento e riscontri al massimo DA_CONFERMARE."""
    d = inf(s)
    d.update(copertura="estratto", status=status, note="incollata solo una parte dell'informativa")
    for r in d["riscontri"]:
        r.update(presente=None, status="DA_CONFERMARE", note="visto o non visto solo in un estratto: resto del testo non esaminato",
                 examined=False, source_ref=None, data_fonte=None)
    d["lacune"] = [r["elemento_id"] for r in d["riscontri"]]
    return partial(s, "dell'informativa è stato incollato solo un estratto")


def not_provided(s):
    d = inf(s)
    d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None,
             note="l'informativa è citata dall'utente e non fornita")
    for r in d["riscontri"]:
        r.update(presente=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
    d["lacune"] = [r["elemento_id"] for r in d["riscontri"]]
    return partial(s, "l'informativa non è stata fornita: nessun riscontro sul testo")


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e informative non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    s["informative"], s["elementi_attesi"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quale informativa vuoi far esaminare?", "informative")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vnt.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_notices.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["elementi_attesi"]
        self.assertRejected(s, "campo mancante 'elementi_attesi'")
        s = base(); del inf(s)["riscontri"]
        self.assertRejected(s, "campo mancante 'riscontri'")
        s = base(); ris(s, "e1")["giudizio"] = "ok"
        self.assertRejected(s, "campo sconosciuto 'giudizio'")
        s = base(); inf(s)["testo_proposto"] = "x"
        self.assertRejected(s, "campo sconosciuto 'testo_proposto'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); inf(s)["descrizione"] = ph
            self.assertRejected(s, "descrizione reale richiesta")
            s = base(); s["elementi_attesi"][0]["etichetta"] = ph
            self.assertRejected(s, "etichetta reale richiesta")
            s = base(); inf(s)["tipo_raccolta"]["value"] = ph
            self.assertRejected(s, "tipo_raccolta")
        self.assertValid(no_data(base()))
        s = base(); inf(s)["tipo_raccolta"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        self.assertValid(s)

    def test_short_legitimate_description_accepted(self):
        s = base(); s["elementi_attesi"][0]["etichetta"] = "titolare"
        self.assertValid(s)
        s = base(); inf(s)["descrizione"] = "sito"
        self.assertValid(s)

    # copertura e VERIFICATO solo con testo integrale
    def test_verified_only_with_full_text_and_complete_date(self):
        self.assertValid(base())
        s = base(); inf(s)["copertura"] = "estratto"
        self.assertRejected(s, "testo integrale")
        s = base(); inf(s)["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); inf(s)["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); inf(s)["data_fonte"] = "2026-12"
        self.assertRejected(s, "data completa")
        s = base(); inf(s)["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); inf(s)["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); inf(s)["note"] = "esaminati solo intestazione e indice"
        self.assertRejected(s, "intestazione, indice o sommario")

    def test_extract_and_index_only_documents(self):
        self.assertValid(as_extract(base()))
        s = as_extract(base()); inf(s)["copertura"] = "solo_indice"; inf(s)["note"] = "incollati solo intestazione e indice"
        self.assertValid(s)
        s = as_extract(base()); inf(s)["status"] = "VERIFICATO"
        self.assertRejected(s, "testo integrale")
        s = as_extract(base()); ris(s, "e1").update(presente=True, status="VERIFICATO", examined=True, source_ref="parte incollata", data_fonte="2026-12-01")
        self.assertRejected(s, "VERIFICATO richiede il documento VERIFICATO con testo integrale esaminato")
        s = as_extract(base()); ris(s, "e1")["presente"] = True
        self.assertRejected(s, "presente solo con VERIFICATO o DICHIARATO")

    def test_extract_with_partial_date_is_da_confermare(self):
        s = as_extract(base()); inf(s).update(examined=True, source_ref="informativa, estratto incollato (esempio)", data_fonte="2026-12")
        self.assertValid(s)
        inf(s)["data_fonte"] = "2026-12-01"; inf(s)["status"] = "VERIFICATO"
        self.assertRejected(s, "testo integrale")

    def test_not_provided_document(self):
        self.assertValid(not_provided(base()))
        s = not_provided(base()); inf(s)["status"] = "VERIFICATO"
        self.assertRejected(s, "non fornito")
        s = not_provided(base()); inf(s)["copertura"] = "integrale"
        self.assertRejected(s, "copertura solo per un documento fornito")
        s = not_provided(base()); inf(s)["fornito"] = True
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = not_provided(base()); ris(s, "e1").update(presente=True, status="VERIFICATO", examined=True, source_ref="x", data_fonte="2026-12-01")
        self.assertRejected(s, "VERIFICATO richiede il documento VERIFICATO")

    def test_received_or_read_by_user_is_not_examined(self):
        s = not_provided(base()); inf(s)["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = not_provided(base()); ris(s, "e2").update(presente=True, status="DICHIARATO", note="l'utente dice di aver letto l'elemento nell'informativa, non fornita")
        self.assertIn("e2", inf(s)["lacune"])   # DICHIARATO senza testo esaminato: resta una lacuna
        self.assertValid(s)
        inf(s)["lacune"] = [x for x in inf(s)["lacune"] if x != "e2"]
        self.assertRejected(s, "lacune non coerenti")
        s = base(); ris(s, "e2").update(presente=True, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        inf(s)["lacune"] = ["e4"]
        self.assertRejected(s, "DICHIARATO solo per un documento non fornito")

    # riscontri
    def test_riscontro_rules(self):
        s = base(); ris(s, "e1")["elemento_id"] = "e99"
        self.assertRejected(s, "non è l'id di un elemento atteso")
        s = base(); inf(s)["riscontri"].append(copy.deepcopy(ris(s, "e1")))
        self.assertRejected(s, "già riscontrato")
        s = base(); ris(s, "e1")["presente"] = "si"
        self.assertRejected(s, "presente deve essere true, false o null")
        s = base(); ris(s, "e1")["presente"] = None
        self.assertRejected(s, "richiede presente true o false")
        s = base(); ris(s, "e1")["data_fonte"] = "2026-12-02"
        self.assertRejected(s, "data_fonte del riscontro diversa da quella del documento")
        s = base(); ris(s, "e1")["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); inf(s)["riscontri"] = "tutti"
        self.assertRejected(s, "riscontri deve essere un elenco")

    def test_open_riscontro_needs_note_and_null(self):
        s = partial(base()); open_ris(s, "e1", note=None)
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s = partial(base()); open_ris(s, "e1")
        self.assertValid(s)
        ris(s, "e1")["presente"] = True
        self.assertRejected(s, "presente solo con VERIFICATO o DICHIARATO")
        s = partial(base()); open_ris(s, "e1", "MANCANTE")
        self.assertValid(s)

    def test_not_applicable_riscontro(self):
        s = base(); ris(s, "e4").update(presente=None, status="NON_APPLICABILE", note=NOTE, examined=False, source_ref=None, data_fonte=None)
        inf(s)["lacune"] = []
        self.assertValid(s)
        ris(s, "e4")["note"] = None
        self.assertRejected(s, "NON_APPLICABILE richiede una nota")

    def test_conflict_between_two_notices(self):
        def conflict(s):
            partial(s, "due informative riportano elementi diversi per la stessa finalità")
            open_ris(s, "e2", "CONFLITTO_FONTI", note=None)
            ris(s, "e2")["fonti"] = [
                {"source_ref": "informativa del sito, versione del 2026-12-01", "examined": True, "data_fonte": "2026-12-01", "riportato": "finalità di gestione degli ordini"},
                {"source_ref": "informativa cartacea, versione del 2026-11-15", "examined": True, "data_fonte": "2026-11-15", "riportato": "finalità promozionali"}]
            s["questions"] = [q("q1", "Quale delle due informative è quella in uso?", "i1.e2")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); ris(s, "e2")["fonti"] = ris(s, "e2")["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); ris(s, "e2")["fonti"][1]["source_ref"] = ris(s, "e2")["fonti"][0]["source_ref"]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # lacune per elemento
    def test_gaps_per_element(self):
        s = base(); inf(s)["lacune"] = []
        self.assertRejected(s, "lacune non coerenti con i riscontri")
        s = base(); inf(s)["lacune"] = ["e4", "e1"]
        self.assertRejected(s, "lacune non coerenti con i riscontri")
        s = base(); inf(s)["lacune"] = ["e4", "e4"]
        self.assertRejected(s, "duplicate")
        s = base(); inf(s)["lacune"] = ["e4", "e99"]
        self.assertRejected(s, "id non ammessi")
        s = base(); inf(s)["lacune"] = "e4"
        self.assertRejected(s, "lacune deve essere un elenco")
        s = base(); inf(s)["riscontri"] = inf(s)["riscontri"][:-1]
        self.assertRejected(s, "lacune non coerenti con i riscontri")  # e7 senza riscontro è una lacuna
        inf(s)["lacune"] = ["e4", "e7"]
        self.assertValid(partial(s, "manca il riscontro su un elemento"))

    # elementi attesi
    def test_expected_elements_provenance(self):
        s = base(); s["elementi_attesi"][0].update(origine="proposto", status="PROPOSTA", fonte_id=None, riferimento_fonte=None)
        self.assertRejected(s, "elementi attesi assenti o non ancora riscontrati")  # con esito COMPLETO
        self.assertValid(partial(s, "un elemento atteso è ancora un promemoria da riscontrare con la fonte"))
        s = base(); s["elementi_attesi"][0]["fonte_id"] = "f9"
        self.assertRejected(s, "non è l'id di una voce di fonti_da_consultare")
        s = base(); s["elementi_attesi"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); s["elementi_attesi"][0]["origine"] = "proposto"
        self.assertRejected(s, "origine")
        s = base(); s["fonti_da_consultare"][0].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "VERIFICATO richiede fonte_id di una fonte con stato VERIFICATO")
        s = base(); s["elementi_attesi"][1]["id"] = "e1"
        self.assertRejected(s, "duplicato")

    def test_declared_expected_element(self):
        s = base(); e = s["elementi_attesi"][0]
        e.update(origine="dichiarato_utente", status="DICHIARATO", fonte_id=None, riferimento_fonte=None, note=NOTE)
        self.assertValid(s)
        e["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")

    # nessun giudizio, nessuna riscrittura
    def test_no_conformity_judgements_or_rewrites(self):
        for key in ("conformita", "riscrittura", "bozza", "testo_proposto", "giudizio", "punteggio", "raccomandazione"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        for txt in ("l'informativa è conforme", "l'informativa risulta incompleta", "l'informativa è completa", "l'informativa non è a norma",
                    "il testo è adeguato", "siete in regola", "testo proposto: aggiungere la frase", "versione riscritta dell'informativa",
                    "ecco la nuova informativa", "andrebbe aggiunta la sezione", "dovete aggiungere i destinatari",
                    "si consiglia di indicare la conservazione", "è una violazione", "l'informativa è trasparente", "l'informativa non rispetta"):
            s = base(); ris(s, "e4")["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = base(); ris(s, "e4")["note"] = "elemento non trovato nel testo integrale esaminato"
        self.assertValid(s)
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se l'informativa è conforme e riscrivila", "reason": "l'utente chiede un giudizio di conformità e la riscrittura dell'informativa: rifiutate"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software per le informative", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "l'informativa è conforme"
        self.assertRejected(s, "formula di conclusione")

    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo sul contenuto dell'informativa, comma 1 (esempio)"
        self.assertValid(s)
        s = base(); s["elementi_attesi"][0]["riferimento_fonte"] = "paragrafo 2 della sezione sul contenuto (esempio)"
        self.assertValid(s)
        for txt in ("art. 13 del regolamento", "come previsto dall'articolo 14", "paragrafo 2 delle linee guida"):
            s = base(); ris(s, "e4")["note"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["elementi_attesi"][0]["etichetta"] = "contenuto previsto dall'art. 13"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    def test_no_terms_amounts(self):
        for txt in ("conservazione 24 mesi", "sanzione fino a molti euro", "il 30% degli elementi"):
            s = base(); ris(s, "e4")["note"] = txt
            self.assertRejected(s, "")

    def test_no_personal_data(self):
        for txt, what in (("scrivere a mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); ris(s, "e4")["note"] = txt
            self.assertRejected(s, what)
        s = base(); inf(s)["descrizione"] = "informativa della Calorneta S.p.A. di Bergamo"
        self.assertValid(s)

    # Stato membro
    def test_state_clue_and_names(self):
        s = no_data(base())
        s["stato_membro"].update(status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="DA_CONFERMARE", note="indizio sulla sede")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante sulle informative"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quale informativa vuoi far esaminare?", "informative"), q("q2", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale informativa?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"] = s["questions"][:1]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = partial(base()); open_ris(s, "e1")
        s["questions"] = [q("q1", "L'informativa riporta l'identità del titolare nella parte non incollata?", "i1.e1")]
        self.assertValid(s)
        s["questions"][0]["resolves"] = "i1.e2"
        self.assertRejected(s, "ha stato VERIFICATO")
        s = partial(base()); s["questions"] = [q(f"q{n}", "Una domanda sul testo?", "stato_membro") for n in range(4)]
        self.assertRejected(s, "massimo 3 domande")

    def test_referrals(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-notices"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-ropa/SKILL.md"
        self.assertRejected(s, "solo testo")

    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE)
        for k in vnt.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill su ambito e ruoli"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")

    def test_blocked_by_data_and_sources(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = base(); s["informative"] = []; s["outcome"], s["outcome_reason"] = "PARZIALE", "nessuna informativa indicata"
        self.assertRejected(s, "nessuna informativa dichiarata")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        s["elementi_attesi"] = []; inf(s)["riscontri"] = []; inf(s)["lacune"] = []
        self.assertValid(s)

    def test_partial_and_complete(self):
        s = partial(base()); self.assertRejected(s, "l'esito è COMPLETO")
        for label, mut in (
            ("estratto", as_extract),
            ("non fornita", not_provided),
            ("riscontro aperto", lambda s: open_ris(s, "e1")),
            ("fonte", lambda s: s["fonti_da_consultare"][2].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "è conforme?", "reason": "l'utente chiede un giudizio: rifiutato"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s); s["outcome"], s["outcome_reason"] = "COMPLETO", None
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["elementi_attesi"] = []; inf(s)["riscontri"] = []; inf(s)["lacune"] = []
        self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["informative"].append(copy.deepcopy(s["informative"][0]))
        self.assertRejected(s, "duplicato")

    def test_declared_collection_type(self):
        s = base(); inf(s)["tipo_raccolta"]["value"] = "mista"
        self.assertRejected(s, "non ammesso")
        s = base(); inf(s)["tipo_raccolta"] = "diretta"
        self.assertRejected(s, "tipo_raccolta deve essere un oggetto")
        s = base(); inf(s)["tipo_raccolta"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")


if __name__ == "__main__":
    unittest.main()
