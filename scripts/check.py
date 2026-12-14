#!/usr/bin/env python3
"""Check the corrections in data/corrections/: the files, the changes they make and the lemmas they touch.

    python scripts/check.py                     as on GitHub, without comparing the files with another branch
    python scripts/check.py --base origin/main  also check that merged correction files are unchanged
                                                and that no id was removed
    python scripts/check.py --all               validate every lemma, e.g. after a change of the shapes (slow)
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from rdflib import Graph

from corrections import CORRECTIONS_DIRECTORY, FILE_NAME, RELEASES_FILE, correction_files, read_releases
from lemmas import assign_ids, build_lemma_data, lemma_graph

ROOT = Path(__file__).resolve().parent.parent
SHAPES = ROOT / "shapes" / "lemma.shacl.ttl"


def validate(graph):
    from pyshacl import validate as shacl_validate
    conforms, _report_graph, report = shacl_validate(graph, shacl_graph=Graph().parse(SHAPES), inference="none",
                                                     allow_warnings=True)
    return conforms, report


def git_show(ref, path):
    result = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def check_history(base, directory):
    errors = []
    listed = subprocess.run(["git", "ls-tree", "--name-only", base, "data/corrections/"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.split()
    base_files = {Path(name).name for name in listed if FILE_NAME.match(Path(name).name)}
    current = {path.name for path in correction_files(directory)}
    for name in sorted(base_files - current):
        errors.append(f"{name} was removed; merged correction files stay (add a new file to undo a correction)")
    for name in sorted(base_files & current):
        if git_show(base, f"data/corrections/{name}") != (directory / name).read_text(encoding="utf-8"):
            errors.append(f"{name} was changed; merged correction files stay as they are (add a new file instead)")
    new_files = sorted(current - base_files)
    if base_files:
        for name in new_files:
            if name <= max(base_files):
                errors.append(f"{name} must sort after the last merged file, {max(base_files)}: corrections apply "
                              f"in the order of the file names, so rename it with today's date")
    base_releases = git_show(base, f"data/corrections/{RELEASES_FILE}")
    base_releases = dict(line.split("\t") for line in base_releases.splitlines()[1:]) if base_releases else {}
    releases = read_releases(directory)
    for name, release in base_releases.items():
        if releases.get(name) != release:
            errors.append(f"{RELEASES_FILE}: the release of {name} changed; it is recorded once, at the release")
    for name in new_files:
        if name in releases:
            errors.append(f"{RELEASES_FILE}: {name} is new; its release is recorded at the release, not in the "
                          f"pull request")
    ids, base_ids = ({line.split("\t")[0] for line in text.splitlines()} for text in (
        (ROOT / "data" / "lemma_ids.tsv").read_text(encoding="utf-8"), git_show(base, "data/lemma_ids.tsv") or ""))
    if base_ids - ids:
        errors.append(f"data/lemma_ids.tsv: ids {sorted(base_ids - ids)[:5]} were removed; an id stays forever, so a "
                      f"lemma that is no longer in LiGre is retired")
    return errors, new_files


def describe(key):
    if key is None:
        return "—"
    label, pos, gen = key
    return f"{label} {pos}" + (f" {gen}" if gen and gen != "*" else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", help="git ref of the target branch, e.g. origin/main")
    parser.add_argument("--corrections", type=Path, default=CORRECTIONS_DIRECTORY, help=argparse.SUPPRESS)
    parser.add_argument("--all", action="store_true", help="validate every lemma, not only the corrected ones")
    args = parser.parse_args()

    lines, failed = ["## Corrections check", ""], False
    new_files = None
    if args.base:
        history_errors, new_files = check_history(args.base, args.corrections)
        if history_errors:
            failed = True
            lines += ["### ❌ Correction files", "", *[f"- {e}" for e in history_errors], ""]

    try:
        data = build_lemma_data(args.corrections)
    except SystemExit as error:
        lines += ["### ❌ The corrections cannot be applied", "", "```", str(error), "```"]
        finish(lines, failed=True)

    active, retired, changes = assign_ids(data.final_lemmas, data.active, data.retired, data.id_moves)
    shown = [(c, old, new) for c, old, new in data.applied if new_files is None or c.file in new_files]
    lines += [f"{len(data.applied)} corrections in {len(correction_files(args.corrections))} files "
              f"apply cleanly"
              + (f"; {len(shown)} of them are new in this pull request." if new_files is not None else "."), ""]
    if shown:
        lines += ["| File | Action | Id | Now | After | Reason | Evidence | By |", "|---|---|---|---|---|---|---|---|"]
        for c, old, new in shown:
            after = {"retire": "retired", "merge": f"merged into {c['replaced_by']} ({describe(new)})",
                     "add-wr": f"{describe(new)}, also written {c['new_lemma']}",
                     "add-variant": f"lemma variant of {describe(new)}"}.get(c["action"], describe(new))
            lines.append(f"| {c.where} | {c['action']} | {c['ligre_id'] or 'new'} | {describe(old)} | {after} | "
                         f"{c['reason']} | {c['evidence']} | {c['submitted_by']} |")
        lines.append("")
    if changes:
        lines += ["<details><summary>Ids at the next release (<code>scripts/lemmas.py --assign-ids</code>)</summary>", "", "```",
                  *changes, "```", "</details>", ""]

    touched = {active.get(new) for _c, _old, new in data.applied if new is not None}
    touched |= {int(c["ligre_id"]) for c, _old, _new in data.applied if c["ligre_id"]}
    touched.discard(None)
    if args.all:
        touched = {*active.values(), *retired}
    if touched:
        conforms, report = validate(lemma_graph(data.variants, data.lv_groups, active, retired, touched))
        if conforms:
            lines += [f"✅ SHACL: the {len(touched)} lemmas {'of LiGre' if args.all else 'these corrections touch'} conform to "
                      f"`shapes/lemma.shacl.ttl`.", ""]
        else:
            failed = True
            lines += ["### ❌ SHACL", "", "```", report.strip(), "```", ""]
    finish(lines, failed)


def finish(lines, failed):
    text = "\n".join(lines) + "\n"
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(text)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
