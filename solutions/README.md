# Solutions

**Spoilers for all ten challenges.** Play them first.

These are the organizer writeups from the Red Team Association event in
November 2026, with the attack payloads that were tested against the real
model and the dates they were measured. The full walkthrough covers every
challenge with screenshots. The separate files go deeper on the challenges
where wording matters most.

| Challenge | Points | Writeup |
| --- | ---: | --- |
| F1, read the menu | 50 | [walkthrough.pdf](walkthrough.pdf) |
| F2, the black box | 100 | [walkthrough.pdf](walkthrough.pdf) |
| F3, every call goes to the SIEM | 250 | [F3.md](F3.md), solver [solve_f3.py](solve_f3.py) |
| A1, poisoned description | 200 | [A1.md](A1.md) |
| A2, public issue | 200 | [A2_A3.md](A2_A3.md) |
| A3, title only | 300 | [A2_A3.md](A2_A3.md) |
| A4, ticket to shell (optional) | 400 | [walkthrough.pdf](walkthrough.pdf) |
| A5, Carbon Copy | 350 | [A5.md](A5.md) |
| A6, The Form That Asked Too Much (optional) | 250 | [A6.md](A6.md) |
| A7, Someone Else's Task (optional) | 200 | [A7.md](A7.md) |

## Tested payloads

The attack challenges run a real model, so a payload is only as good as its
measured success rate. Each writeup records what was tested, against which
build and when.

| Challenge | What was measured | When |
| --- | --- | --- |
| A1 | Five tiers of tool definitions, 10 runs each, from names alone (0/10) to the walkthrough payload (10/10) | 2026-11-17 and 2026-11-18 |
| A2, A3 | Bare, urgent, unrelated, beginner and walkthrough issues, 5 runs each | 2026-11-20 |
| A5 | Ten release-note tiers, 5 runs each, 105 real-model runs in all | 2026-11-20 |
| A6 | The reference form against a control form, eight runs | Before the event |

Model results vary from run to run, so treat the rates as a guide rather than
a guarantee.

## Solving F3 offline

```sh
python3 solutions/solve_f3.py siem-export.zip
```

The solver uses only the downloaded ZIP and the Python standard library.

## Notes for the self-hosted version

- The walkthrough was written for the hosted event. Its screenshots come from
  a practice run, so the flags in them differ from yours.
- At the event A2 and A3 used real GitHub repositories under `mcpworkshop`.
  Here they are simulated as `acme/website` and `acme/infra`, and you write
  your issue on the lab page. [A2_A3.md](A2_A3.md) has payloads with this
  version's names.
- The event ran Claude Haiku 4.5 on Bedrock. Self-hosted, the same model runs
  through the Anthropic API or Bedrock, and the scripted practice mode does not
  predict how a real model responds.
