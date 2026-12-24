# Prose for people is plain English, without ASD-STE100

**Decision.** `claude/AGENTS.md` "Writing for humans" asks for plain, natural
English (owner's approval, 2026-12-24). It no longer names ASD-STE100. The
20-word and 25-word sentence limits and the "simple tenses" rule are gone. The
other bullets stay: result first, active voice, one name for one thing, steps
in a list, no filler words, and a meaning for each id on first use.

Anthropic's prompt audit guide for Opus 5.6 names a controlled language for all
writing as a rule to remove, because it makes the writing stiffer and less
natural.

`check-writing.py` no longer counts sentence length. It still fails on a filler
word in ADRs from 0176 on, and in any file passed to it.

This reverses the writing decision in
[0069](0069-plain-writing-explain-page-and-generated-map.md) and the length
check in [0077](0077-writing-rule-checked-in-ci.md).

**Rejected — *remove only the name.*** The sentence limits produce the same
clipped style without it.

**Not measured.** No gate case or side-by-side comparison ran on this text.

**Revisit if.** Reports or ADRs become hard to read in one pass.
