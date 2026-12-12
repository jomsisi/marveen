#!/usr/bin/env python3
"""HOMOGLYPHISOLATED1212: an entirely non-Latin word standing in Latin text.

WHAT THIS GUARDS, and why the existing suites could not. The shared rule
(scripts/lib/mixed_script.py) is WORD-LOCAL: it asks whether ONE word mixes
Latin with another script. So a word written ENTIRELY in Cyrillic passes -- by
design, because a Russian sentence and a Greek symbol are legitimate text, and
#1541 removed a gate that refused them. Three real cases are on record where
that design let a contaminated word through (messages 3993, 4853, daily log
2443 -- all the same three-letter word in Hungarian prose).

THE DISTINGUISHING FEATURE IS THE RUN, not the script. A foreign quote is MANY
consecutive non-Latin words; a contaminated token is ONE, between Latin words.
Both directions are measured here: without the pair, the rule could be "any
pure non-Latin word" and every refusal assertion would still pass while #1541's
exemption quietly died.

WHY A SEPARATE FILE FROM scripts/__tests__/agent-msg-homoglyph.test.sh: that
suite drives scripts/lib/homoglyph.py (the agent-msg.sh route). THIS one drives
the hook's inter-agent arm, which only engages on a RAW curl POST to
/api/messages -- a different entry point in a different file. A first attempt at
this measurement sent `bash scripts/agent-msg.sh ...` through the hook and got
exit 0 for every case; the positive control below is what exposed it, because
the mixed-script case must be refused by the PRE-EXISTING rule and was not.

Run: python3 <thisfile>   Exit 0 = all pass.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(os.path.dirname(HERE), "hooks", "outgoing-copy-gate.py")

# Built from CODEPOINTS so this file is not itself a homoglyph carrier: a test
# that pastes the contaminated form becomes the next scan's hit, and whoever
# "fixes" the test deletes the evidence.
LONE = chr(0x430) + chr(0x433) + chr(0x430)          # three Cyrillic letters
RUN2 = chr(0x434) + chr(0x43E) + chr(0x43C) + " " + chr(0x441) + chr(0x430) + chr(0x434)
ONE = chr(0x430)                                      # a single Cyrillic letter
MIXED = "k" + chr(0x43E) + "rtya"                     # the PRE-EXISTING rule's case
GREEK1 = chr(0x394)                                   # standalone GREEK CAPITAL DELTA


def payload(text: str):
    """The fleet's raw-curl inter-agent shape: a quoted heredoc body."""
    body = json.dumps({"from_agent": "sanyiba", "to_agent": "boss", "content": text},
                      ensure_ascii=False)
    cmd = ("curl -s -X POST http://localhost:3420/api/messages "
           "-H 'Content-Type: application/json' --data-binary @- <<'JSON'\n"
           + body + "\nJSON")
    return {"tool_name": "Bash", "tool_input": {"command": cmd}}


def run_gate(text: str):
    proc = subprocess.run(
        [sys.executable, GATE], input=json.dumps(payload(text)).encode(),
        capture_output=True)
    return proc.returncode, proc.stderr.decode("utf-8", "replace")


CASES = [
    # name, text, expected exit
    ("an isolated all-Cyrillic word is BLOCKED",
     "Hat " + LONE + ", akkor ezt most megmertem", 2),
    # POSITIVE CONTROL for the instrument itself: this must be blocked by the
    # rule that already existed. If it passes, the harness is not reaching the
    # inter-agent arm and every other 0 below means nothing.
    ("POSITIVE CONTROL: a mixed-script word is still blocked (pre-existing rule)",
     "A " + MIXED + " azonositoja megvan", 2),
    # #1541's two exemptions, which this change must NOT undo.
    ("a TWO-word non-Latin run is SENT (a quote, not contamination)",
     "Idezet: " + RUN2 + " -- ennyi", 0),
    ("a standalone Greek symbol is SENT (technical notation)",
     "A kesleltetes " + GREEK1 + " = 12 ms volt", 0),
    # A KNOWN, DELIBERATE GAP. Hungarian has one-letter words, so a lone
    # Cyrillic letter where a Hungarian "a" belongs passes. Dropping the length
    # test costs 83 findings instead of 16 on the same 29k-line corpus. If this
    # case ever FAILS, that is a policy change needing its own measurement.
    ("a ONE-letter non-Latin word passes -- documented blind spot",
     "ez " + ONE + " hianyzo betu esete", 0),
    ("clean Hungarian is SENT",
     "Teljesen rendes magyar szoveg, arvizturo tukorfurogep", 0),
    # THE NEIGHBOUR CONDITION CANNOT BE MEASURED ON THIS PATH, and the reason is
    # worth recording. This arm does not inspect the prose: _ia_payload joins
    # EVERY string VALUE of the JSON envelope with newlines, so `from_agent` and
    # `to_agent` ("sanyiba", "boss") stand next to the content as Latin words.
    # A message whose content is ONLY the foreign word is therefore still
    # refused here -- the envelope supplies the neighbour. (A first version of
    # this case expected exit 0; the EXPECTATION was wrong, not the code.) The
    # condition is measured on the raw-text path instead, in
    # scripts/__tests__/agent-msg-homoglyph.test.sh.
    ("content that is ONLY the foreign word is still blocked (the envelope gives the neighbour)",
     LONE, 2),
    # Unit notation stays neutral on this path too (HOMOGLYPHMICRO924).
    ("unit notation is SENT (micro sign, superscript)",
     "a keses 40 " + chr(0xB5) + "s volt, a terfogat 5 cm" + chr(0xB3), 0),
]

failed = []
for name, text, want in CASES:
    got, err = run_gate(text)
    ok = got == want
    if not ok:
        failed.append(name)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: exit={got} want={want}")
    if not ok and err:
        print("        stderr: " + err.strip().replace("\n", " | ")[:300])

# The refusal must NAME the script and say what passes, or the next person
# reaches for a workaround instead of rewriting the word.
rc, err = run_gate("Hat " + LONE + ", akkor ennyi")
for label, probe in (
    ("names the finding", "MAGANYOS NEM-LATIN SZO"),
    ("names the script", "CYRILLIC"),
    ("says a foreign QUOTE is exempt", "IDEZET"),
    ("says a ONE-letter word is exempt", "EGYBETUS"),
):
    ok = probe in err
    if not ok:
        failed.append(label)
    print(f"  [{'PASS' if ok else 'FAIL'}] the refusal {label}")

print(f"\n{len(CASES) + 4 - len(failed)}/{len(CASES) + 4} passed")
sys.exit(1 if failed else 0)
