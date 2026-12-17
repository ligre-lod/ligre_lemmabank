#!/usr/bin/env python3
import argparse
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from pyshacl import validate
from rdflib import Graph

from corrections import CORRECTIONS_DIRECTORY, FILE_NAME, RELEASES_FILE, correction_files, read_releases
from lemmas import LEMMA_IDS, assign_ids, build_lemma_data, lemma_graph

ROOT = Path(__file__).resolve().parent.parent
SHAPES = ROOT / "shapes" / "lemma.shacl.ttl"


def git_show(ref, path):
    result = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def correction_file_names(ref):
    listed = subprocess.run(["git", "ls-tree", "--name-only", ref, "data/corrections/"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.split()
    return {Path(path).name for path in listed if FILE_NAME.match(Path(path).name)}


def merged_file_errors(base, merged_names, names):
    errors = [f"{name} was removed; merged correction files stay (add a new file to undo a correction)"
              for name in sorted(merged_names - names)]
    errors += [f"{name} was changed; merged correction files stay as they are (add a new file instead)"
               for name in sorted(merged_names & names)
               if git_show(base, f"data/corrections/{name}")
               != (CORRECTIONS_DIRECTORY / name).read_text(encoding="utf-8")]
    if merged_names:
        last = max(merged_names)
        errors += [f"{name} must sort after the last merged file, {last}: corrections apply in the order of the file "
                   f"names, so rename it with today's date"
                   for name in sorted(names - merged_names) if name <= last]
    return errors


def release_record_errors(base, new_names):
    base_text = git_show(base, f"data/corrections/{RELEASES_FILE}") or ""
    base_releases = dict(line.split("\t") for line in base_text.splitlines()[1:])
    releases = read_releases()
    errors = [f"{RELEASES_FILE}: the release of {name} changed; it is recorded once, at the release"
              for name, release in base_releases.items() if releases.get(name) != release]
    errors += [f"{RELEASES_FILE}: {name} is new; its release is recorded at the release, not in the pull request"
               for name in sorted(new_names) if name in releases]
    return errors


def removed_id_errors(base):
    def ids(text):
        return {line.split("\t")[0] for line in text.splitlines()}

    removed = ids(git_show(base, "data/lemma_ids.tsv") or "") - ids(LEMMA_IDS.read_text(encoding="utf-8"))
    if not removed:
        return []
    return [f"data/lemma_ids.tsv: ids {sorted(removed)[:5]} were removed; an id stays forever, so a lemma that is no "
            f"longer in LiGre is retired"]


def describe(key):
    if key is None:
        return "—"
    label, pos, gender = key
    return f"{label} {pos}" + (f" {gender}" if gender and gender != "*" else "")


def describe_result(correction, new):
    match correction["action"]:
        case "retire":
            return "retired"
        case "merge":
            return f"merged into {correction['replaced_by']} ({describe(new)})"
        case "add-wr":
            return f"{describe(new)}, also written {correction['new_lemma']}"
        case "add-variant":
            return f"lemma variant of {describe(new)}"
        case "remove-variant":
            return f"no longer a lemma variant of {describe(new)}"
    return describe(new)


def corrections_table(applied):
    if not applied:
        return []
    rows = [f"| {correction.where} | {correction['action']} | {correction['ligre_id'] or 'new'} | {describe(old)} | "
            f"{describe_result(correction, new)} | {correction['reason']} | {correction['evidence']} | "
            f"{correction['submitted_by']} |" for correction, old, new in applied]
    return ["| File | Action | Id | Now | After | Reason | Evidence | By |", "|---|---|---|---|---|---|---|---|",
            *rows, ""]


def id_changes_section(changes):
    if not changes:
        return []
    return ["<details><summary>Ids at the next release (<code>scripts/lemmas.py --assign-ids</code>)</summary>", "",
            "```", *changes, "```", "</details>", ""]


def corrected_ids(data):
    changed = {data.id_by_key[new] for _correction, _old, new in data.applied_corrections if new in data.id_by_key}
    return changed | {int(correction["ligre_id"]) for correction, _old, _new in data.applied_corrections
                      if correction["ligre_id"]}


def validate_lemmas(data, check_all):
    lemma_ids = {*data.id_by_key.values(), *data.retired} if check_all else corrected_ids(data)
    if not lemma_ids:
        return [], True
    conforms, _report_graph, report = validate(lemma_graph(data, lemma_ids), shacl_graph=Graph().parse(SHAPES),
                                               inference="none", allow_warnings=True)
    if not conforms:
        return ["### ❌ SHACL", "", "```", report.strip(), "```", ""], False
    scope = "of LiGre" if check_all else "these corrections touch"
    return [f"✅ SHACL: the {len(lemma_ids)} lemmas {scope} conform to `shapes/lemma.shacl.ttl`.", ""], True


def check(base, check_all):
    lines, succeeded = ["## Corrections check", ""], True
    names = {path.name for path in correction_files()}
    new_names = names
    if base:
        merged_names = correction_file_names(base)
        new_names = names - merged_names
        errors = [*merged_file_errors(base, merged_names, names), *release_record_errors(base, new_names),
                  *removed_id_errors(base)]
        if errors:
            succeeded = False
            lines += ["### ❌ Correction files", "", *[f"- {error}" for error in errors], ""]

    try:
        data = build_lemma_data()
    except SystemExit as error:
        return [*lines, "### ❌ The corrections cannot be applied", "", "```", str(error), "```"], False

    shown = [applied for applied in data.applied_corrections if applied[0].file in new_names]
    count = f"{len(data.applied_corrections)} corrections in {len(names)} files apply cleanly"
    lines += [count + (f"; {len(shown)} of them are new in this pull request." if base else "."), ""]
    id_by_key, retired, changes = assign_ids(data)
    lines += [*corrections_table(shown), *id_changes_section(changes)]
    validation, conforms = validate_lemmas(replace(data, id_by_key=id_by_key, retired=retired), check_all)
    return [*lines, *validation], succeeded and conforms


def main():
    parser = argparse.ArgumentParser(description="Check the corrections in data/corrections/: the files, the changes "
                                                 "they make and the lemmas they touch.")
    parser.add_argument("--base", help="git ref of the target branch, e.g. origin/main: also check that merged "
                                       "correction files are unchanged and that no id was removed")
    parser.add_argument("--all", action="store_true",
                        help="validate every lemma, e.g. after a change of the shapes (slow)")
    arguments = parser.parse_args()

    lines, succeeded = check(arguments.base, arguments.all)
    report = "\n".join(lines) + "\n"
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(report)
    sys.exit(0 if succeeded else 1)


if __name__ == "__main__":
    main()
