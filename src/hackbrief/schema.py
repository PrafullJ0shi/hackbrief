"""The brief: the facts hackbrief returns, each with its evidence and status."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

DELIVERABLES = ("repo", "video", "deck", "live_link", "pdf_or_document")


@dataclass
class Fact:
    value: object = None
    quote: str = ""
    verified: bool = False
    note: str = ""


@dataclass
class Brief:
    title: str = ""
    url: str = ""
    deadline: Fact = field(default_factory=Fact)        # value: {"local","tz","converted","zone"}
    team: Fact = field(default_factory=Fact)            # value: {"min": int, "max": int}
    fee: Fact = field(default_factory=Fact)             # value: "free" | "paid" | None
    deliverables: dict = field(default_factory=dict)    # name -> Fact(value=True)
    eligibility: Fact = field(default_factory=Fact)     # value: short text
    warnings: list = field(default_factory=list)
    mode: str = "rules"                                 # "agent" or "rules"
    model: str = ""
    steps: list = field(default_factory=list)           # tool-call trace

    def to_dict(self) -> dict:
        return asdict(self)
