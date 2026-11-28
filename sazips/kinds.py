"""Every kind of call in a zip, judged for one month: what a brief lists under "Police calls".

Every kind the city defines is judged by the one rule (sazips/rules.py). None are grouped by hand. A kind that
averages 30 calls a month is judged as a zip is. A smaller kind must also clear the chance check, so it is called
out only when its change is more than luck could explain, and is otherwise too few to judge.

The list has four parts, and every kind with a call to show is in one of them:

  outside    kinds people start that are called out, the furthest from their usual range first
  inside     kinds people start that are inside their usual range, most calls first
  officers   kinds officers mostly start themselves (sazips/starts.py) that could be judged, most calls first. Each
             says so if it is outside its usual range. They are listed apart, and the brief's sentence is drawn from
             the others: a traffic stop is not something people call about.
  few        kinds too few to judge, whoever starts them, most calls first. Nothing is said about these, so who
             starts them changes nothing: a label-less row under "Started by officers" would read as inside its range.

One thing is left out: a kind with no call this month, none last month and none in the 12 months of its usual range.
Its row would read "0, usual 0 to 0": there is nothing to count.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import rules


@dataclass(frozen=True)
class Kind:
    name: str               # the city's own name for the kind of call
    verdict: rules.Verdict


@dataclass(frozen=True)
class Kinds:
    outside: list
    inside: list
    officers: list
    few: list

    @property
    def judged(self) -> list:
        """The kinds the brief's sentence speaks of: those people start that got a verdict, called out first."""
        return self.outside + self.inside


def called_out(verdict: rules.Verdict) -> tuple:
    """Where a kind outside its usual range comes, in the list and in the brief's sentence, as a key to sort by.

    One that is unusually high or low comes before one that is a single month outside, however far that one moved:
    the rule calls two months unusual and one month not. Within each, the furthest from its own average comes first,
    in standard deviations.
    """
    return (not verdict.flagged, -verdict.departure)


def judge(types: dict, zip_code: str, month: str, first: str, by_officers=frozenset()) -> Kinds:
    """`types` maps (zip, kind) to a series of monthly counts: counts.load_types(path, "calls")."""
    outside, inside, officers, few = [], [], [], []
    for (z, name), series in types.items():
        if z != zip_code:
            continue
        v = rules.judge(series, month, first)
        if not (v.this.count or v.last.count or any(count for _, count in v.baseline)):
            continue
        kind = Kind(name, v)
        if v.status == rules.FEW:
            few.append(kind)
        elif name in by_officers:
            officers.append(kind)
        elif v.status == rules.INSIDE:
            inside.append(kind)
        else:
            outside.append(kind)
    most_calls = lambda kind: (-kind.verdict.this.count, kind.name)
    # As the brief's sentence orders them: the unusually high and low first, then the furthest out.
    outside.sort(key=lambda kind: (*called_out(kind.verdict), -kind.verdict.this.count, kind.name))
    for part in (inside, officers, few):
        part.sort(key=most_calls)
    return Kinds(outside, inside, officers, few)
