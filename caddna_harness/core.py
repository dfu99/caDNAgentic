"""Cost accounting + result types for the caDNAgentic generation harness.

The CostMeter is the measurement instrument the PI asked for: it accumulates
per-call token usage (from `anthropic` `response.usage`, or any equivalent dict)
across a whole prompt->structure generation, and converts it to USD using the
committed pricing table. It is backend-agnostic — the same meter measures a live
Anthropic tool-use loop or a replayed transcript.
"""
import json, os, time, dataclasses
from dataclasses import dataclass, field
from typing import Optional

_HERE = os.path.dirname(os.path.abspath(__file__))
PRICING = json.load(open(os.path.join(_HERE, "pricing.json")))


@dataclass
class Usage:
    """One API call's token usage (mirrors anthropic response.usage fields)."""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @classmethod
    def from_response(cls, usage) -> "Usage":
        """Accept an anthropic `response.usage` object OR a plain dict."""
        g = (lambda k: getattr(usage, k, None)) if not isinstance(usage, dict) else usage.get
        return cls(
            input_tokens=g("input_tokens") or 0,
            output_tokens=g("output_tokens") or 0,
            cache_creation_input_tokens=g("cache_creation_input_tokens") or 0,
            cache_read_input_tokens=g("cache_read_input_tokens") or 0,
        )


class CostMeter:
    """Accumulate token usage across an agentic generation and price it in USD."""

    def __init__(self, model: str):
        if model not in PRICING["models"]:
            raise ValueError("no pricing for model %r (have %s)" % (model, list(PRICING["models"])))
        self.model = model
        self.calls = 0
        self.u = Usage()

    def add(self, usage) -> "CostMeter":
        u = Usage.from_response(usage)
        self.calls += 1
        self.u.input_tokens += u.input_tokens
        self.u.output_tokens += u.output_tokens
        self.u.cache_creation_input_tokens += u.cache_creation_input_tokens
        self.u.cache_read_input_tokens += u.cache_read_input_tokens
        return self

    # --- token totals ---
    @property
    def total_input(self) -> int:
        # anthropic reports uncached input separately from cache create/read
        return self.u.input_tokens + self.u.cache_creation_input_tokens + self.u.cache_read_input_tokens

    @property
    def total_tokens(self) -> int:
        return self.total_input + self.u.output_tokens

    # --- dollars ---
    @property
    def cost_usd(self) -> float:
        p = PRICING["models"][self.model]
        cr = PRICING["cache_read_mult"]; cw = PRICING["cache_write_mult"]
        in_cost = (
            self.u.input_tokens                 * p["input"]
            + self.u.cache_creation_input_tokens * p["input"] * cw
            + self.u.cache_read_input_tokens     * p["input"] * cr
        ) / 1e6
        out_cost = self.u.output_tokens * p["output"] / 1e6
        return in_cost + out_cost

    def to_dict(self) -> dict:
        return {
            "model": self.model, "api_calls": self.calls,
            "input_tokens": self.u.input_tokens,
            "cache_creation_input_tokens": self.u.cache_creation_input_tokens,
            "cache_read_input_tokens": self.u.cache_read_input_tokens,
            "output_tokens": self.u.output_tokens,
            "total_tokens": self.total_tokens,
            "cost_usd": round(self.cost_usd, 6),
        }


@dataclass
class GenResult:
    """The outcome of generating one structure from one prompt."""
    prompt: str
    model: str
    ok: bool
    scaffold_nt: Optional[int] = None      # single scaffold strand length (NOT 2x dsDNA)
    n_nt: Optional[int] = None             # total nucleotides
    design_dir: Optional[str] = None       # where design.oxdna/.top live
    cost: dict = field(default_factory=dict)   # CostMeter.to_dict()
    exports: dict = field(default_factory=dict)  # {format: path}
    fidelity: dict = field(default_factory=dict)  # objective shape-fidelity verdict (any backend)
    notes: str = ""
    wall_s: float = 0.0

    def row(self) -> dict:
        d = dataclasses.asdict(self)
        c = d.pop("cost", {}) or {}
        d["tokens"] = c.get("total_tokens")
        d["cost_usd"] = c.get("cost_usd")
        d["api_calls"] = c.get("api_calls")
        return d
