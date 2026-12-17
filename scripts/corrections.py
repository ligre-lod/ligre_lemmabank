import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

COLUMNS = ["action", "ligre_id", "lemma", "pos", "gender", "new_lemma", "new_pos", "new_gender", "replaced_by",
           "reason", "evidence", "submitted_by"]
REQUIRED_COLUMNS = ("reason", "evidence", "submitted_by")
NEW_VALUE_COLUMNS = ("new_lemma", "new_pos", "new_gender")
ACTIONS = ("correct", "add", "merge", "retire", "add-wr", "add-variant", "remove-variant")
POS_TAGS = ("ADJ", "ADP", "ADV", "AUX", "CCONJ", "DET", "INTJ", "NOUN", "NUM", "PART", "PRON", "PROPN", "PUNCT",
            "SCONJ", "SYM", "VERB", "X")
GENDERED_POS_TAGS = ("NOUN", "PROPN")
GENDERS = ("m", "f", "n")
CORRECTIONS_DIRECTORY = Path(__file__).resolve().parent.parent / "data" / "corrections"
FILE_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}_[a-z0-9][a-z0-9-]*\.tsv$")
RELEASES_FILE = "RELEASES.tsv"
OTHER_FILES = {"README.md", RELEASES_FILE}


class CorrectionError(ValueError):
    pass


@dataclass
class Correction:
    file: str
    line: int
    values: dict

    def __getitem__(self, column):
        return self.values[column].strip()

    @property
    def where(self):
        return f"{self.file}:{self.line}"


def gender_code(pos, gender):
    if pos in GENDERED_POS_TAGS:
        return gender
    if pos == "ADJ":
        return "*"
    return None


def correction_files(directory=CORRECTIONS_DIRECTORY):
    return sorted(path for path in Path(directory).iterdir() if FILE_NAME.match(path.name))


def misnamed_files(directory=CORRECTIONS_DIRECTORY):
    return sorted(path.name for path in Path(directory).iterdir()
                  if not FILE_NAME.match(path.name) and path.name not in OTHER_FILES)


def read_releases(directory=CORRECTIONS_DIRECTORY):
    path = Path(directory) / RELEASES_FILE
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as stream:
        return {row["file"]: row["release"] for row in csv.DictReader(stream, delimiter="\t")}


def write_releases(releases, directory=CORRECTIONS_DIRECTORY):
    lines = ["file\trelease", *(f"{name}\t{release}" for name, release in releases.items())]
    (Path(directory) / RELEASES_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_corrections(directory=CORRECTIONS_DIRECTORY):
    corrections = []
    errors = [f"{name}: a correction file is named YYYY-MM-DD_short-description.tsv (lowercase, hyphens)"
              for name in misnamed_files(directory)]
    for path in correction_files(directory):
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if reader.fieldnames != COLUMNS:
                errors.append(f"{path.name}: the columns must be {COLUMNS}, found {reader.fieldnames}")
                continue
            for line, row in enumerate(reader, start=2):
                if None in row or None in row.values():
                    errors.append(f"{path.name}:{line}: the row does not have {len(COLUMNS)} tab-separated columns")
                    continue
                corrections.append(Correction(path.name, line, row))
    return corrections, errors


def lemma_key(correction, prefix=""):
    pos = correction[f"{prefix}pos"]
    return correction[f"{prefix}lemma"], pos, gender_code(pos, correction[f"{prefix}gender"] or None)


def is_one_word(text):
    return bool(text) and not any(character.isspace() for character in text)


def lemma_value_errors(correction, prefix=""):
    lemma, pos, gender = correction[f"{prefix}lemma"], correction[f"{prefix}pos"], correction[f"{prefix}gender"]
    errors = []
    if not is_one_word(lemma):
        errors.append(f"{prefix}lemma must be one word without spaces")
    if pos not in POS_TAGS:
        errors.append(f"{prefix}pos {pos!r} is not a Universal Dependencies tag {POS_TAGS}")
    if pos == "NOUN" and gender not in GENDERS:
        errors.append(f"a NOUN needs {prefix}gender m, f or n")
    if pos == "PROPN" and gender and gender not in GENDERS:
        errors.append(f"a PROPN has {prefix}gender m, f or n, or none")
    if pos not in GENDERED_POS_TAGS and gender:
        errors.append(f"only NOUN and PROPN have a gender; leave {prefix}gender empty")
    return errors


def added_lemma_errors(correction):
    errors = [f"an add has only new_lemma, new_pos and new_gender; leave {column} empty"
              for column in ("ligre_id", "lemma", "pos", "gender", "replaced_by") if correction[column]]
    return errors + lemma_value_errors(correction, "new_")


def added_written_form_errors(correction):
    errors = []
    if not is_one_word(correction["new_lemma"]):
        errors.append("an add-wr needs the written form in new_lemma, one word without spaces")
    if correction["new_pos"] or correction["new_gender"]:
        errors.append("an add-wr keeps the part of speech and gender; leave new_pos and new_gender empty")
    return errors


def changed_lemma_errors(correction):
    action = correction["action"]
    errors = []
    if not correction["ligre_id"].isdigit():
        errors.append("ligre_id must be the id of the lemma (the number in its IRI)")
    errors += lemma_value_errors(correction)
    if action in ("correct", "add-variant", "remove-variant"):
        errors += lemma_value_errors(correction, "new_")
        if not errors and lemma_key(correction) == lemma_key(correction, "new_"):
            errors.append("the new values are the same as the current ones")
    elif action == "add-wr":
        errors += added_written_form_errors(correction)
    elif any(correction[column] for column in NEW_VALUE_COLUMNS):
        errors.append(f"a {action} has no new values; leave new_lemma, new_pos and new_gender empty")
    if action == "merge" and not correction["replaced_by"].isdigit():
        errors.append("a merge needs replaced_by, the id of the lemma that replaces it")
    if action != "merge" and correction["replaced_by"]:
        errors.append("only a merge has replaced_by")
    return errors


def missing_column_errors(correction):
    return [f"{column} is required" for column in REQUIRED_COLUMNS if not correction[column]]


class CorrectedLemmas:
    def __init__(self, lemma_keys, extra_written_forms, variant_groups, id_by_key):
        self.extra_written_forms = {key: list(forms) for key, forms in extra_written_forms.items()}
        self.variant_groups = {group: list(keys) for group, keys in variant_groups.items()}
        self.renamed = {}
        self.merged = {}
        self.applied = []
        self.errors = []

        self.id_by_key = id_by_key
        self.published_key_by_id = {lemma_id: key for key, lemma_id in id_by_key.items()}
        self.first_key_by_id = {}
        self.current_key_by_id = {}
        self.slots = list(lemma_keys)
        self.slot_by_key = {key: slot for slot, key in enumerate(self.slots)}
        self.groups_by_key = defaultdict(list)
        for group, keys in self.variant_groups.items():
            for key in keys:
                self.groups_by_key[key].append(group)
        self.next_group = max((int(group) for group in self.variant_groups), default=0) + 1

    @property
    def lemma_keys(self):
        return [key for key in self.slots if key is not None]

    def apply_all(self, corrections):
        for correction in corrections:
            self.apply(correction)
        self.check_published_ids()
        self.follow_renames()
        unique_groups = {group: list(dict.fromkeys(keys)) for group, keys in self.variant_groups.items()}
        self.variant_groups = {group: keys for group, keys in unique_groups.items() if len(keys) >= 2}

    def apply(self, correction):
        action = correction["action"]
        if action not in ACTIONS:
            self.add_errors(correction, [f"action {action!r} must be one of {ACTIONS}"])
            return
        self.add_errors(correction, missing_column_errors(correction))
        value_errors = added_lemma_errors(correction) if action == "add" else changed_lemma_errors(correction)
        if value_errors:
            self.add_errors(correction, value_errors)
            return
        try:
            old, new = self.add_lemma(correction) if action == "add" else self.change_lemma(correction)
        except CorrectionError as error:
            self.add_errors(correction, [str(error)])
            return
        self.applied.append((correction, old, new))

    def add_errors(self, correction, messages):
        self.errors += [f"{correction.where}: {message}" for message in messages]

    def add_lemma(self, correction):
        new = lemma_key(correction, "new_")
        if new in self.slot_by_key:
            raise CorrectionError(f"the lemma {new} already exists")
        self.slot_by_key[new] = len(self.slots)
        self.slots.append(new)
        return None, new

    def change_lemma(self, correction):
        lemma_id, old = int(correction["ligre_id"]), lemma_key(correction)
        self.check_current_values(lemma_id, old)
        self.first_key_by_id.setdefault(lemma_id, old)
        self.current_key_by_id.setdefault(lemma_id, old)
        change = {"correct": self.correct, "merge": self.merge, "retire": self.retire,
                  "add-wr": self.add_written_form, "add-variant": self.add_variant,
                  "remove-variant": self.remove_variant}[correction["action"]]
        return old, change(correction, lemma_id, old)

    def check_current_values(self, lemma_id, key):
        current = self.current_key_by_id.get(lemma_id, key)
        if current != key:
            raise CorrectionError(f"after the earlier corrections, lemma {lemma_id} is {current}, not {key}")
        if key not in self.slot_by_key:
            raise CorrectionError(f"there is no lemma {key} (lemma, pos and gender must be its current values)")
        if self.id_by_key.get(key, lemma_id) != lemma_id:
            raise CorrectionError(f"{key} has id {self.id_by_key[key]}, not {lemma_id}")

    def correct(self, correction, lemma_id, old):
        new = lemma_key(correction, "new_")
        if new in self.slot_by_key:
            raise CorrectionError(f"the lemma {new} already exists (id {self.id_by_key.get(new)}); "
                                  f"use a merge to make one lemma of the two")
        self.rename(old, new)
        self.current_key_by_id[lemma_id] = new
        return new

    def merge(self, correction, lemma_id, old):
        target_id = int(correction["replaced_by"])
        target = self.current_key(target_id)
        if target not in self.slot_by_key or target_id == lemma_id:
            raise CorrectionError(f"replaced_by {target_id} is not another current lemma")
        written_forms = [old[0], *self.extra_written_forms.get(old, [])]
        self.remove(old)
        target_forms = self.extra_written_forms.setdefault(target, [])
        target_forms += [form for form in written_forms if form != target[0] and form not in target_forms]
        self.merged[old] = target
        self.current_key_by_id[lemma_id] = None
        return target

    def retire(self, _correction, lemma_id, old):
        self.remove(old)
        self.current_key_by_id[lemma_id] = None

    def add_written_form(self, correction, lemma_id, key):
        written_form = correction["new_lemma"]
        if written_form == key[0] or written_form in self.extra_written_forms.get(key, []):
            raise CorrectionError(f"lemma {lemma_id} already has the written form {written_form}")
        self.extra_written_forms.setdefault(key, []).append(written_form)
        return key

    def add_variant(self, correction, _lemma_id, key):
        variant = lemma_key(correction, "new_")
        if variant not in self.slot_by_key:
            raise CorrectionError(f"there is no lemma {variant} to link as lemma variant (add it in an earlier row)")
        if set(self.groups_by_key[key]) & set(self.groups_by_key[variant]):
            raise CorrectionError(f"{key} and {variant} are already lemma variants")
        self.join_variant_groups(key, variant)
        return variant

    def remove_variant(self, correction, _lemma_id, key):
        variant = lemma_key(correction, "new_")
        shared = set(self.groups_by_key[key]) & set(self.groups_by_key.get(variant, []))
        if not shared:
            raise CorrectionError(f"{key} and {variant} are not lemma variants")
        for group in shared:
            self.variant_groups[group] = [member for member in self.variant_groups[group] if member != variant]
            self.groups_by_key[variant].remove(group)
        return variant

    def current_key(self, lemma_id):
        return self.current_key_by_id.get(lemma_id, self.published_key_by_id.get(lemma_id))

    def rename(self, old, new):
        slot = self.slot_by_key.pop(old)
        self.slots[slot] = new
        self.slot_by_key[new] = slot
        if old in self.extra_written_forms:
            self.extra_written_forms[new] = self.extra_written_forms.pop(old)
        for group in self.groups_by_key.pop(old, []):
            self.variant_groups[group] = [new if key == old else key for key in self.variant_groups[group]]
            self.groups_by_key[new].append(group)
        self.renamed[old] = new

    def remove(self, old):
        self.slots[self.slot_by_key.pop(old)] = None
        self.extra_written_forms.pop(old, None)
        for group in self.groups_by_key.pop(old, []):
            self.variant_groups[group] = [key for key in self.variant_groups[group] if key != old]

    def join_variant_groups(self, key, variant):
        groups = list(dict.fromkeys([*self.groups_by_key[key], *self.groups_by_key[variant]]))
        if not groups:
            groups = [str(self.next_group)]
            self.variant_groups[groups[0]] = []
            self.next_group += 1
        kept, *absorbed = groups
        joining = [key, variant]
        for group in absorbed:
            joining += self.variant_groups.pop(group)
        self.variant_groups[kept] = list(dict.fromkeys([*self.variant_groups[kept], *joining]))
        for member in joining:
            self.groups_by_key[member] = [kept]

    def check_published_ids(self):
        for lemma_id, first in self.first_key_by_id.items():
            published = self.published_key_by_id.get(lemma_id)
            if published not in (first, self.current_key_by_id[lemma_id]):
                self.errors.append(f"ligre_id {lemma_id}: data/lemma_ids.tsv has {published}, but the corrections "
                                   f"start from {first}")

    def follow_renames(self):
        for replacements in (self.renamed, self.merged):
            for old, target in replacements.items():
                while target in self.renamed and target not in self.slot_by_key:
                    target = self.renamed[target]
                replacements[old] = target


def apply_corrections(lemma_keys, extra_written_forms, variant_groups, id_by_key, corrections):
    corrected = CorrectedLemmas(lemma_keys, extra_written_forms, variant_groups, id_by_key)
    corrected.apply_all(corrections)
    return corrected
