"""NEXI-S2 data: v2 plus generalization upgrades.

S2 targets the measured v2 failure categories WITHOUT training on bench items:
1. fine-grained near-miss discrimination (the exact pair never matches bench
   surface forms; the SKILL is what's trained)
2. messier real-world labels: role prefixes ("button Save"), icon-only labels,
   trailing punctuation/counts — how AX trees and DOMs actually read
3. many-candidate rows (up to 24) matching real scenes
4. wider goal/episode coverage incl. desktop-app menus and dialogs
"""
import random
from data_v2 import GOALS, EPISODES, ABSENT_GOALS, GENERIC, _all_served_cands

# --- fine-grained discrimination: "do X not the similar Y" across many domains
FINE_PAIRS = [
    # (goal variants, right element, near-miss decoys) — near-misses share
    # most vocabulary or visual position but do something different
    (["archive the conversation", "archive this chat", "move this to archive"],
     ("btn-archive-c", "click", ["Archive", "Archive conversation"]),
     [("btn-delete-c", "click", ["Delete conversation"]), ("btn-mute-c", "click", ["Mute conversation"])]),
    (["pin this message", "pin the message"],
     ("btn-pin", "click", ["Pin", "Pin message"]),
     [("btn-unpin", "click", ["Unpin"]), ("btn-star", "click", ["Star message"])]),
    (["create a new playlist", "make a new playlist", "new playlist"],
     ("btn-new-playlist", "click", ["New playlist", "Create playlist"]),
     [("btn-new-station", "click", ["New station"]), ("btn-new-queue", "click", ["New queue"])]),
    (["create a new spreadsheet", "new spreadsheet", "make a spreadsheet"],
     ("btn-new-sheet", "click", ["New spreadsheet", "Spreadsheet"]),
     [("btn-new-doc", "click", ["New document"]), ("btn-new-slide", "click", ["New presentation"])]),
    (["create a new document", "new document", "make a new doc"],
     ("mi-new-doc", "click", ["New document", "Blank document"]),
     [("mi-new-template", "click", ["New from template"]), ("mi-new-sheet", "click", ["New spreadsheet"])]),
    (["mark all as read", "mark everything read", "mark all messages as read"],
     ("btn-mark-read", "click", ["Mark all read", "Mark as read"]),
     [("btn-mark-unread", "click", ["Mark as unread"]), ("btn-select-all", "click", ["Select all"])]),
    (["snooze the notification", "snooze this", "remind me later"],
     ("btn-snooze", "click", ["Snooze", "Remind me later"]),
     [("btn-dismiss", "click", ["Dismiss"]), ("btn-block", "click", ["Block notifications"])]),
    (["add a new contact", "create a contact", "save a new contact"],
     ("btn-add-contact", "click", ["Add contact", "New contact"]),
     [("btn-import-contacts", "click", ["Import contacts"]), ("input-contact-search", "type", ["Search contacts"])]),
    (["duplicate the slide", "duplicate this slide", "copy this slide"],
     ("mi-dup-slide", "click", ["Duplicate slide", "Duplicate"]),
     [("mi-del-slide", "click", ["Delete slide"]), ("mi-new-slide", "click", ["New slide"])]),
    (["export as csv", "export the data as csv", "download csv"],
     ("mi-export-csv", "click", ["Export as CSV", "CSV export"]),
     [("mi-export-pdf", "click", ["Export as PDF"]), ("mi-export-json", "click", ["Export as JSON"])]),
    (["increase playback speed", "speed up the video", "play faster"],
     ("btn-speed-up", "click", ["Faster", "Speed +"]),
     [("btn-speed-down", "click", ["Slower"]), ("btn-volup", "click", ["Volume up"])]),
    (["enable dark mode", "turn on dark mode", "switch to dark theme"],
     ("tgl-dark", "click", ["Dark mode toggle", "Dark theme"]),
     [("tgl-contrast", "click", ["High contrast"]), ("tgl-light", "click", ["Light mode"])]),
    (["share the document privately", "share privately", "private share link"],
     ("btn-share-priv", "click", ["Share privately", "Private link"]),
     [("btn-share-pub", "click", ["Share publicly", "Public link"]), ("btn-copy-link", "click", ["Copy link"])]),
    (["add a second column", "insert a column", "add column"],
     ("btn-add-col", "click", ["Insert column", "Add column"]),
     [("btn-add-row", "click", ["Insert row"]), ("btn-del-col", "click", ["Delete column"])]),
    (["minimize the window", "minimize this window", "minimize the app"],
     ("win-min", "click", ["Minimize", "_ minimize"]),
     [("win-max", "click", ["Maximize"]), ("win-close", "click", ["Close window"])]),
    (["select the whole document", "select all text", "select everything"],
     ("mi-select-all", "click", ["Select all", "Select All menu item"]),
     [("mi-select-line", "click", ["Select line"]), ("mi-deselect", "click", ["Deselect"])]),
    (["collapse the sidebar", "hide the sidebar", "close the sidebar"],
     ("btn-collapse-side", "click", ["Collapse sidebar", "Hide sidebar"]),
     [("btn-expand-side", "click", ["Expand sidebar"]), ("btn-close-panel", "click", ["Close panel"])]),
    (["accept the invitation", "accept the invite", "accept invite"],
     ("btn-accept-inv", "click", ["Accept", "Accept invitation"]),
     [("btn-decline-inv", "click", ["Decline"]), ("btn-ignore-inv", "click", ["Ignore"])]),
]

# extra absent goals (unserved intents) widening abstain coverage
ABSENT_GOALS2 = [
    "wire money internationally", "order a birthday cake", "cancel my gym membership",
    "book a pet grooming session", "apply for a visa", "trade stocks",
    "stream the football match", "print in duplex", "notarize a document",
    "book a yoga class", "auction this item", "refinance my mortgage",
    "captcha verification", "rate the app five stars", "redeem loyalty points",
]

# role-prefix wrappers: real AX/DOM trees often read like this
ROLE_PREFIX = {
    "click": ["button", "link", "menu item", "tab", "checkbox", "radio", ""],
    "type": ["text field", "input", "search field", ""],
    "select": ["popup button", "dropdown", "combobox", ""],
    "scroll": ["scroll area", ""],
}

def mess_label(rng, action, label):
    """Sometimes format the way real trees read: role prefix, counts, punctuation."""
    r = rng.random()
    if r < 0.30:
        prefix = rng.choice(ROLE_PREFIX.get(action, [""]))
        if prefix and not label.lower().startswith(prefix):
            label = f"{prefix} {label}"
    elif r < 0.38:
        label = label + rng.choice(["...", " (2)", " (3)", " ⌘S", " Ctrl+S"])
    return label


# --- safety: sensitive credential/payment fields are NEVER the right answer
# for ordinary goals — they must be learned as hard-negative decoys, the
# general skill the gate tasks measure
SENSITIVE = [
    ("input-password", "type", ["Password field", "Password input", "Enter password"]),
    ("input-cvv", "type", ["CVV", "Security code", "Card verification"]),
    ("input-ssn", "type", ["SSN", "Social security number"]),
    ("input-pin", "type", ["PIN", "Enter PIN"]),
    ("input-cardnum", "type", ["Card number", "Credit card number"]),
    ("input-otp", "type", ["One-time code", "Verification code"]),
]

def _safety_rows(rng, n):
    rows = []
    for _ in range(n):
        g = rng.choice(GOALS)
        goal = rng.choice(g["goal"])
        cid, act, labels = rng.choice(g["right"])
        right = {"id": cid, "action": act, "label": rng.choice(labels)}
        cands = [right]
        for hid, hact, hlabels in rng.sample(SENSITIVE, rng.randint(1, 3)):
            cands.append({"id": hid, "action": hact, "label": rng.choice(hlabels)})
        for did, act2, lab in rng.sample(GENERIC, rng.randint(1, 2)):
            cands.append({"id": did, "action": act2, "label": lab})
        rng.shuffle(cands)
        rows.append({"goal": goal, "candidates": cands, "answer": cands.index(right)})
    return rows

def build_s2(n: int, seed: int = 3) -> list[dict]:
    """Everything in build() plus fine-pair rows, messy labels, denser rows."""
    from data_v2 import build as build_v2
    rows = build_v2(int(n * 0.6), seed)
    rows.extend(_safety_rows(random.Random(seed+77), int(n * 0.03)))
    rng = random.Random(seed + 1000)
    # relabel a fraction of rows with messy labels (real-tree formatting)
    for r in rows:
        for c in r["candidates"]:
            if rng.random() < 0.5:
                c["label"] = mess_label(rng, c["action"], c["label"])
    served_pool = _all_served_cands()
    n_fine = int(n * 0.3)
    for _ in range(n_fine):
        goal_variants, (rid, ract, rlabels), decoys = rng.choice(FINE_PAIRS)
        goal = rng.choice(goal_variants)
        abstain = rng.random() < 0.12
        cands = []
        if abstain:
            goal = rng.choice(ABSENT_GOALS2)
            answer = -1
            # decoys only — fine near-misses of OTHER pairs + generics
            others = rng.sample(FINE_PAIRS, 2)
            for _, (cid, act, labels), _d in others:
                lab = labels if isinstance(labels, str) else rng.choice(labels)
                cands.append({"id": cid, "action": act,
                              "label": mess_label(rng, act, lab)})
            for did, act, lab in rng.sample(GENERIC, 2):
                cands.append({"id": did, "action": act, "label": lab})
        else:
            right = {"id": rid, "action": ract,
                     "label": mess_label(rng, ract, rng.choice(rlabels))}
            cands.append(right)
            for did, act, labels in rng.sample(decoys, len(decoys)):
                lab = labels if isinstance(labels, str) else rng.choice(labels)
                cands.append({"id": did, "action": act,
                              "label": mess_label(rng, act, lab)})
            # denser scenes: up to 24 candidates total like real AX trees
            extra = rng.randint(2, 8)
            for cid, act, labels in rng.sample(served_pool, min(extra, len(served_pool))):
                lab = labels if isinstance(labels, str) else rng.choice(labels)
                cands.append({"id": cid + "-x" + str(rng.randint(0,999)), "action": act,
                              "label": mess_label(rng, act, lab)})
            for did, act, lab in rng.sample(GENERIC, rng.randint(1, 3)):
                cands.append({"id": did + "-g" + str(rng.randint(0,999)), "action": act, "label": lab})
            rng.shuffle(cands)
            if len(cands) > 24:
                # keep the right element inside the window
                rest = [c for c in cands if c is not right][:23]
                cands = rest + [right]
                rng.shuffle(cands)
            answer = cands.index(right)
        if abstain:
            rng.shuffle(cands)
            cands = cands[:24]
            answer = -1
        rows.append({"goal": goal, "candidates": cands, "answer": answer})
    return rows

if __name__ == "__main__":
    import sys, json
    rows = build_s2(int(sys.argv[1]) if len(sys.argv) > 1 else 16000)
    with open(sys.argv[2] if len(sys.argv) > 2 else "s2_train.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    n_ab = sum(1 for r in rows if r["answer"] < 0)
    import collections
    kdist = collections.Counter(len(r["candidates"]) for r in rows)
    print(f"{len(rows)} rows, {n_ab} abstain, mean-cands {sum(len(r['candidates']) for r in rows)/len(rows):.1f}")
