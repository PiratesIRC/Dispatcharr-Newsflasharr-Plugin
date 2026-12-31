"""Settings form for Dispatcharr 0.34 and later.

Dispatcharr 0.34.0 added collapsible ``section`` fields, a ``rows`` height for
``text`` fields, ``multiselect`` pick lists and ``table`` fields. All of them
need ``manifest_version`` 1 in ``plugin.json``, and Dispatcharr 0.33 and
earlier drop a field of a type they do not know (0.33.0 ``loader.py``
``_normalize_fields``). So the plugin keeps its flat form in ``Plugin.fields``,
which every version reads, and ``build_form`` here builds the 0.34 copy for
``Plugin.get_fields``, which only 0.34 and later call.

Three text settings are drawn as pick lists and a table under NEW ids, because
a multiselect or table needs a list value and a stored text value under the
same id would break the form (the frontend calls ``.map`` on it). The old ids
are kept: 0.33 still edits them, and ``legacy_settings`` writes a new list
value back into the old id's text form before any parser reads the settings,
so every parser and validator in this plugin reads one form. Nothing here ever
writes to the database: the write-back is applied to an in-memory copy.

Stdlib only and standalone-loadable, like every module here except plugin.py.
The channel and event names are passed in, so this module imports no sibling.
"""
from __future__ import annotations

import copy
import importlib.util
import json

# The ``info`` fields that head each group of settings in the flat form.
SECTION_PREFIX = "_section_"
# Id suffix of the info field that keeps a section header's explanation,
# because a 0.34 section marker shows only its label.
ABOUT_SUFFIX = "_about"
# Id infix of the titled info fields a long help text is split into.
HELP_SUFFIX = "_help_"

# Groups a typical operator rarely opens start closed. Start here, Channels,
# Email and Routing stay open: they are the first-run path.
COLLAPSED_SECTIONS = frozenset((
    "_section_ticker",
    "_section_ticker_look",
    "_section_noise",
    "_section_privacy",
    "_section_dispatcharr",
    "_section_advanced",
))

# Starting height, in lines, of text fields. routing_rules is drawn as a text
# box only when its saved JSON cannot be shown as table rows.
TEXT_ROWS = {"routing_rules": 6}

# new id: old id
LIST_SETTINGS = {
    "default_channel_list": "default_channels",
    "dispatcharr_event_list": "dispatcharr_events",
}
RULES_NEW_ID = "routing_rule_rows"
RULES_OLD_ID = "routing_rules"
NEW_ID_BY_OLD_ID = {old: new for new, old in LIST_SETTINGS.items()}
NEW_ID_BY_OLD_ID[RULES_OLD_ID] = RULES_NEW_ID
NEW_IDS = frozenset(NEW_ID_BY_OLD_ID.values())

# Table columns. Every match key route() reads, the channel list, and the
# exclusive flag; routing.RULE_KEYS and the lint's match keys are the source.
RULE_KEYS = frozenset(("match", "channels", "exclusive"))
MATCH_KEYS = ("source", "event", "severity")
SEVERITIES = ("critical", "warning", "info")
SEVERITY_ANY = "any"

NEW_FIELDS = {
    "default_channel_list": {
        "label": "Default channels",
        "description": "Where alerts go unless a routing rule says otherwise. "
                       "NOTHING PICKED MEANS NOTHING IS DELIVERED: pick at "
                       "least one. Picking ticker will not put every alert on "
                       "your TV; it still obeys the Ticker settings below.",
    },
    "dispatcharr_event_list": {
        "label": "Extra events (advanced)",
        "description": "Fine-grain choice of Dispatcharr events, added on top "
                       "of the toggles above. Validate checks chatty events "
                       "and overlap with Sentinelarr.",
    },
    RULES_NEW_ID: {
        "label": "Routing rules",
        "description": "One row per rule. A row matches an event when every "
                       "filled-in cell among Source, Event and Severity "
                       "matches; leave a cell blank (or Severity on Any) to "
                       "match everything there. Channels is a comma-separated "
                       "list of channel names (discord, webhook, ntfy, "
                       "apprise, smtp, connect, ticker). A matched rule ADDS "
                       "its channels to the default channels unless Only "
                       "these channels is ticked. Click Validate after "
                       "editing.",
        "columns": {"source": "Source", "event": "Event",
                    "severity": "Severity", "channels": "Channels",
                    "exclusive": "Only these channels"},
    },
}

# Help text that changes in the 0.34 form, keyed by field id there. Each value
# is (short text, [(title, paragraph), ...]); the paragraphs follow the field as
# titled info fields, because Dispatcharr draws help text as one plain
# paragraph. An info field's text is in ``description``, as is every other
# field's here (this plugin never uses ``help_text``).
HELP_PARAGRAPHS = {
    "_section_start" + ABOUT_SUFFIX: (
        "New here? RELOAD this page before you change anything; an old tab "
        "silently reverts your settings when it saves. Then fill in ONE "
        "channel below; ntfy needs both server and topic; email needs "
        "server, From and Recipients. Pick that channel in Default channels "
        "under Routing. Then click Validate, then Test; only Test proves a "
        "channel works.",
        [],
    ),
    "_section_ticker" + ABOUT_SUFFIX: (
        "Draws alert text over live video. Needs a Dispatcharr Output "
        "Profile with the drawtext filter (see README) and only reaches "
        "devices whose playlist URL carries ?output_profile=<id>. It "
        "RE-ENCODES video for those devices, and a banner cannot be "
        "dismissed from a TV remote.",
        [("REMOVING THIS PLUGIN LATER?",
          "Delete that Output Profile FIRST; without the ticker file, ffmpeg "
          "fails to start and those devices hang on a stream that never "
          "loads, with no error anywhere.")],
    ),
}

_supports_034 = None


def supports_034_form():
    """True when the running Dispatcharr has the 0.34 settings form.

    Read from whether ``apps.plugins.field_versions`` (added in 0.34.0)
    exists, so the answer is the same in every uWSGI worker and in the
    collector thread, which reads the settings row itself and never sees what
    ``get_fields`` built. Cached per process. Never raises: outside Dispatcharr
    (tests) the answer is False.
    """
    global _supports_034
    if _supports_034 is None:
        try:
            _supports_034 = importlib.util.find_spec(
                "apps.plugins.field_versions") is not None
        except Exception:
            _supports_034 = False
    return _supports_034


def is_section_header(field):
    """True for an ``info`` field whose id marks the start of a settings group."""
    return (isinstance(field, dict) and field.get("type") == "info"
            and str(field.get("id", "")).startswith(SECTION_PREFIX))


def split_list(value):
    """A comma-separated setting, or a list, as trimmed non-empty strings."""
    if isinstance(value, (list, tuple)):
        parts = [str(v) for v in value]
    elif value is None:
        return []
    else:
        parts = str(value).split(",")
    return [p.strip() for p in parts if p.strip()]


# --------------------------------------------------------------- routing rules

def _clean_text(value):
    """A match value a table cell can hold unchanged, else None.

    Empty or whitespace-padded values are refused rather than trimmed: the
    lint reports them as never matching, and a trimmed or blank cell would
    change the rule's meaning (a blank cell matches everything)."""
    if not isinstance(value, str) or not value or value != value.strip():
        return None
    return value


def rules_to_rows(raw):
    """Saved routing rules (a JSON string or a list) -> (rows, reason).

    ``reason`` is None when every rule converts to a row and back with the
    same meaning; otherwise it names the first rule that cannot, and ``rows``
    is empty, so the form keeps the JSON text box instead of losing anything.
    """
    rules = raw
    if isinstance(rules, str):
        if not rules.strip():
            return [], None
        try:
            rules = json.loads(rules)
        except (TypeError, ValueError):
            return [], "the saved rules are not valid JSON"
    if rules is None:
        return [], None
    if not isinstance(rules, list):
        return [], "the saved rules are not a list"
    rows = []
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict):
            return [], f"rule {i} is not an object"
        extra = set(rule) - RULE_KEYS
        if extra:
            return [], f"rule {i} has the key {sorted(extra)[0]!r}"
        match = rule.get("match", {})
        if not isinstance(match, dict):
            return [], f"rule {i} has a match that is not an object"
        unknown = set(match) - set(MATCH_KEYS)
        if unknown:
            return [], f"rule {i} matches on {sorted(unknown)[0]!r}"
        row = {}
        for key in MATCH_KEYS:
            if key not in match:
                row[key] = SEVERITY_ANY if key == "severity" else ""
                continue
            value = _clean_text(match[key])
            if value is None or (key == "severity" and value.lower() == SEVERITY_ANY):
                return [], f"rule {i} has a {key} value a table cell cannot hold"
            row[key] = value
        channels = rule.get("channels", [])
        if not isinstance(channels, list) or not all(
                isinstance(c, str) and "," not in c for c in channels):
            return [], f"rule {i} has channels that are not a list of names"
        row["channels"] = ", ".join(c.strip() for c in channels if c.strip())
        exclusive = rule.get("exclusive", False)
        if not isinstance(exclusive, bool):
            return [], f"rule {i} has an exclusive value that is not true or false"
        row["exclusive"] = exclusive
        rows.append(row)
    return rows, None


def rows_to_rules(rows):
    """Table rows -> a list of routing rules in the JSON form the parsers read.

    A row with every cell empty is dropped. A row with match cells but no
    channels is kept, so Validate reports it. ``exclusive`` is written only
    when ticked, which route() treats the same as false.
    """
    rules = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        match = {}
        for key in MATCH_KEYS:
            value = row.get(key)
            value = value.strip() if isinstance(value, str) else ""
            if value and not (key == "severity" and value.lower() == SEVERITY_ANY):
                match[key] = value
        channels = split_list(row.get("channels"))
        exclusive = row.get("exclusive") is True
        if not match and not channels and not exclusive:
            continue
        rule = {"match": match, "channels": channels}
        if exclusive:
            rule["exclusive"] = True
        rules.append(rule)
    return rules


# ------------------------------------------------------------------ write-back

def legacy_settings(settings, form_defaults=None):
    """Return a copy of ``settings`` with each new list or table value written
    back into its old text setting, so the rest of the plugin reads one form.

    Applied only when Dispatcharr has the 0.34 form (``supports_034_form``):
    on 0.33 a list left over from a 0.34 install is ignored, because the
    operator edits the text box there.

    ``form_defaults`` are the defaults ``build_form`` gave the new fields. In
    ``run()`` Dispatcharr fills a never-saved field with that default, which
    was built from the old text value when the plugin loaded; skipping a value
    equal to it keeps a later direct edit of the old setting in force, as it is
    in the collector, which reads the stored row with no defaults filled in.
    """
    out = dict(settings or {})
    if not supports_034_form():
        return out
    defaults = form_defaults or {}
    for new_id, old_id in LIST_SETTINGS.items():
        value = out.get(new_id)
        if isinstance(value, list) and not (new_id in defaults and value == defaults[new_id]):
            out[old_id] = ", ".join(split_list(value))
    value = out.get(RULES_NEW_ID)
    if isinstance(value, list) and not (RULES_NEW_ID in defaults and value == defaults[RULES_NEW_ID]):
        out[RULES_OLD_ID] = json.dumps(rows_to_rules(value))
    return out


# ----------------------------------------------------------------- form build

def _options(names, extra=(), labels=None):
    """Options for ``names`` in the given order, then each ``extra`` value not
    already present. An extra is never left out: Dispatcharr rejects a save
    holding a value that is not an option."""
    labels = labels or {}
    out, seen = [], set()
    for name in list(names or ()) + list(extra or ()):
        name = str(name or "").strip()
        if name and name not in seen:
            seen.add(name)
            out.append({"value": name, "label": labels.get(name, name)})
    return out


def _canonical(values, names):
    """Each value spelled as the matching name (case-insensitive), else as
    typed. The parsers lowercase these names, so the meaning is unchanged."""
    by_key = {str(n).lower(): str(n) for n in names or ()}
    return [by_key.get(v.lower(), v) for v in values]


def _stored_list(settings, new_id):
    value = (settings or {}).get(new_id)
    return split_list(value) if isinstance(value, list) else []


def _stored_rows(settings, new_id):
    value = (settings or {}).get(new_id)
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def pick_list_fields(flat_fields, settings=None, channel_names=(), event_labels=None):
    """Return the flat form with the three text settings replaced by pick
    lists and a table under their new ids. The input is not modified.

    ``settings`` are the SAVED settings (Dispatcharr passes them without
    defaults). A new field's default is built from the old text setting, so an
    install that never saved the new field shows its current values.
    ``channel_names`` is ``channels.KNOWN``; ``event_labels`` maps each
    Dispatcharr event name to its label (``dispatcharr_events.EVENTS``).
    """
    settings = settings or {}
    event_labels = event_labels or {}
    out = []
    for field in flat_fields or []:
        if not isinstance(field, dict) or field.get("id") not in NEW_ID_BY_OLD_ID:
            out.append(copy.deepcopy(field) if isinstance(field, dict) else field)
            continue
        old_id = field["id"]
        new_id = NEW_ID_BY_OLD_ID[old_id]
        meta = NEW_FIELDS[new_id]
        old_value = settings.get(old_id, field.get("default", ""))

        if new_id == "default_channel_list":
            default = _canonical(split_list(old_value), channel_names)
            options = _options(channel_names, default + _stored_list(settings, new_id))
        elif new_id == "dispatcharr_event_list":
            default = _canonical(split_list(old_value), list(event_labels))
            labels = {name: f"{name} ({label['label']})"
                      if isinstance(label, dict) and label.get("label") else name
                      for name, label in event_labels.items()}
            options = _options(list(event_labels), default + _stored_list(settings, new_id),
                               labels)
        else:
            stored = _stored_rows(settings, new_id)
            rows, reason = rules_to_rows(old_value)
            if reason is not None and not isinstance(settings.get(new_id), list):
                # Keep the JSON text box, taller, with the reason above it.
                out.append({"id": RULES_OLD_ID + "_table_note", "label": "Routing rules",
                            "type": "info",
                            "description": f"These rules are shown as JSON because "
                                           f"{reason}. Fix that and press the refresh "
                                           f"control on the Plugins page to edit them "
                                           f"as a table."})
                out.append(copy.deepcopy(field))
                continue
            used = [r.get("severity") for r in rows + stored if r.get("severity")]
            columns = [
                {"id": "source", "label": meta["columns"]["source"], "type": "string"},
                {"id": "event", "label": meta["columns"]["event"], "type": "string"},
                {"id": "severity", "label": meta["columns"]["severity"], "type": "select",
                 "options": _options((SEVERITY_ANY,) + SEVERITIES, used,
                                     {SEVERITY_ANY: "Any"})},
                {"id": "channels", "label": meta["columns"]["channels"], "type": "string"},
                {"id": "exclusive", "label": meta["columns"]["exclusive"], "type": "boolean"},
            ]
            # A table draws only its label, not its help text, so the
            # explanation goes in an info field above it and the table has none.
            out.append({"id": new_id + ABOUT_SUFFIX, "label": meta["label"], "type": "info",
                        "description": meta["description"]})
            table = {"id": new_id, "label": "", "type": "table", "columns": columns}
            if reason is None:
                # Built from the old JSON, so an install that never saved the
                # table shows its rules. With no default (the old JSON cannot
                # be shown and a saved table exists) form_defaults() records
                # None, which never equals a list, so legacy_settings always
                # writes the saved table back.
                table["default"] = rows
            out.append(table)
            continue

        out.append({"id": new_id, "label": meta["label"], "type": "multiselect",
                    "default": default, "options": options,
                    "description": meta["description"]})
    return out


def sectioned_fields(flat_fields):
    """Return the form rearranged into collapsible sections.

    Each section header becomes a ``section`` marker with the same id, and
    every field after it, up to the next header, gets ``"section": <id>``. A
    header's explanation moves to an ``info`` field ``<id>_about`` at the top
    of its section. Fields before the first header stay ungrouped. Long help
    is split per ``HELP_PARAGRAPHS``. The input is not modified.
    """
    out = []
    current = None
    for field in flat_fields or []:
        if not isinstance(field, dict):
            continue
        if is_section_header(field):
            current = field["id"]
            out.append({"id": current, "label": field.get("label") or current,
                        "type": "section", "collapsed": current in COLLAPSED_SECTIONS})
            text = field.get("description")
            if text:
                about = {"id": current + ABOUT_SUFFIX, "label": "", "type": "info",
                         "description": text, "section": current}
                out.append(about)
                out.extend(_split_help(about, current))
            continue
        item = copy.deepcopy(field)
        if current is not None:
            item["section"] = current
        if item.get("type") == "text" and item.get("id") in TEXT_ROWS:
            item["rows"] = TEXT_ROWS[item["id"]]
        out.append(item)
        out.extend(_split_help(item, current))
    return out


def _split_help(item, section):
    """Replace the field's help with its short form (in place) and return the
    rest as titled info fields that follow it."""
    spec = HELP_PARAGRAPHS.get(item.get("id"))
    if not spec:
        return []
    short, paragraphs = spec
    item["description"] = short
    extra = []
    for number, (title, text) in enumerate(paragraphs, start=1):
        info = {"id": f"{item['id']}{HELP_SUFFIX}{number}", "label": title,
                "type": "info", "description": text}
        if section is not None:
            info["section"] = section
        extra.append(info)
    return extra


def build_form(flat_fields, settings=None, channel_names=(), event_labels=None):
    """The 0.34 form: pick lists and the rules table, then sections."""
    return sectioned_fields(pick_list_fields(flat_fields, settings, channel_names,
                                             event_labels))


def form_defaults(form):
    """{new id: default} for the new fields in a built form, for
    ``legacy_settings``."""
    return {f["id"]: copy.deepcopy(f.get("default"))
            for f in form or [] if isinstance(f, dict) and f.get("id") in NEW_IDS}
