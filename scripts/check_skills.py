#!/usr/bin/env python3
"""Controlli statici del catalogo (solo libreria standard).

Verifica: frontmatter (name = cartella, description non vuota), sezioni minime,
link relativi esistenti, coerenza tra cartelle skill e tabella del README,
presenza di fonti ufficiali. Non valida la correttezza giuridica o il
comportamento agentico delle skill.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Ogni voce elenca le intestazioni accettate (il repo usa due varianti di template).
REQUIRED = (
    ("Competenza e criterio di attivazione", "Obiettivo"),
    ("Input necessari", "Input"),
    ("Metodo", "Procedura"),
    ("Output atteso", "Output"),
    ("Stati e esiti", "Stati e esiti"),
    ("Limiti e sicurezza", "Limiti"),
    ("Fonti ufficiali di partenza", "Fonti ufficiali"),
)


def skills():
    return sorted(p for p in ROOT.glob("*/SKILL.md"))


def check_skill(path):
    errs = []
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
    if not m:
        return [f"{path.parent.name}: frontmatter assente o malformato"]
    if m.group(1).strip() != path.parent.name:
        errs.append(f"{path.parent.name}: name '{m.group(1)}' diverso dalla cartella")
    if len(m.group(2).strip()) < 20:
        errs.append(f"{path.parent.name}: description troppo breve")
    for options in REQUIRED:
        if not any(f"## {o}\n" in text for o in options):
            errs.append(f"{path.parent.name}: sezione mancante '{options[0]}' (o '{options[1]}')")
    for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)", text):
        if not (path.parent / link.split("#")[0]).exists():
            errs.append(f"{path.parent.name}: link relativo rotto '{link}'")
    if not re.search(r"https?://", text):
        errs.append(f"{path.parent.name}: nessuna fonte ufficiale (URL)")
    return errs


def check_readme(names):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    linked = set(re.findall(r"\(([^/)]+)/SKILL\.md\)", readme))
    errs = [f"README: skill non elencata '{n}'" for n in sorted(set(names) - linked)]
    errs += [f"README: link a skill inesistente '{n}'" for n in sorted(linked - set(names))]
    m = re.search(r"Catalogo di (\d+) skill", readme)
    if m and int(m.group(1)) != len(names):
        errs.append(f"README: dichiara {m.group(1)} skill, trovate {len(names)}")
    return errs


def main():
    files = skills()
    if not files:
        print("Nessuna skill trovata"); return 1
    errs = [e for f in files for e in check_skill(f)]
    errs += check_readme([f.parent.name for f in files])
    for e in errs:
        print("ERRORE", e)
    print(f"{len(files)} skill controllate, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
