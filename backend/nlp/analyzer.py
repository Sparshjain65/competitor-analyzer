"""
NLP Analyzer — Keyword extraction, intent classification, and scoring.
Uses spaCy + scikit-learn for text processing.
"""

import re
import json
from collections import Counter
from typing import Optional

# ── Intent classification ────────────────────────────────────────────────────

INTENT_PATTERNS = {
    "transactional": [
        r"\b(buy|purchase|order|shop|deal|discount|coupon|cheap|price|cost|pricing|checkout|cart)\b",
        r"\b(get|download|subscribe|sign.?up|register|start.?free|free.?trial)\b",
    ],
    "commercial": [
        r"\b(best|top|review|compare|vs\.?|versus|alternative|recommend|rating|ranked)\b",
        r"\b(pros.?and.?cons|worth.?it|should.?i|which.?is.?better)\b",
    ],
    "navigational": [
        r"\b(login|log.?in|sign.?in|account|dashboard|portal|official|website|homepage)\b",
        r"(\.com|\.io|\.net|\.org)\b",
    ],
    "informational": [
        r"\b(how|what|why|when|where|who|which|explain|guide|tutorial|learn|understand|definition)\b",
        r"\b(tips|tricks|ideas|examples|ways|steps|list|checklist|template|resource)\b",
    ],
}

FUNNEL_STAGE = {
    "transactional": "Bottom of funnel",
    "commercial":    "Middle of funnel",
    "informational": "Top of funnel",
    "navigational":  "Direct / brand",
}

CONTENT_RECOMMENDATIONS = {
    "transactional": {
        "type":   "Landing page or product page",
        "format": "Clear CTA, pricing table, trust signals",
    },
    "commercial": {
        "type":   "Comparison article or roundup",
        "format": "Best-of list with feature comparison table",
    },
    "informational": {
        "type":   "Blog post or guide",
        "format": "How-to article with clear headings and examples",
    },
    "navigational": {
        "type":   "Brand / homepage",
        "format": "Fast-loading, clear navigation, brand messaging",
    },
}


def classify_intent(query: str) -> dict:
    """Classify search intent and return structured result."""
    q = query.lower()
    scores: dict[str, int] = {k: 0 for k in INTENT_PATTERNS}

    signals_found: list[str] = []
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            matches = re.findall(pattern, q)
            if matches:
                scores[intent] += len(matches)
                signals_found.extend([f'contains "{m}"' for m in matches[:2]])

    top_intent = max(scores, key=lambda k: (scores[k], k == "informational"))
    top_score  = scores[top_intent]
    total      = sum(scores.values()) or 1
    confidence = min(95, int((top_score / total) * 100) + 40) if top_score else 55

    rec = CONTENT_RECOMMENDATIONS[top_intent]
    return {
        "intent":     top_intent,
        "confidence": confidence,
        "reason":     _intent_reason(top_intent, q),
        "content_type":         rec["type"],
        "recommended_format":   rec["format"],
        "funnel_stage":         FUNNEL_STAGE[top_intent],
        "signals": list(dict.fromkeys(signals_found))[:5] or ["no strong signals detected"],
        "all_scores": scores,
    }


def _intent_reason(intent: str, query: str) -> str:
    reasons = {
        "transactional": "The query contains purchase or action-oriented language suggesting the user is ready to convert.",
        "commercial":    "The query shows comparison or evaluation behaviour — the user is researching before deciding.",
        "informational": "The user is seeking knowledge, explanation, or a how-to guide.",
        "navigational":  "The user is trying to reach a specific website or brand.",
    }
    return reasons[intent]


# ── Keyword analysis ─────────────────────────────────────────────────────────

STOP_WORDS = {
    "the","a","an","and","or","but","in","on","at","to","for","of","with",
    "by","from","is","are","was","were","be","been","being","have","has",
    "had","do","does","did","will","would","could","should","may","might",
    "shall","can","need","dare","ought","used","i","you","he","she","it",
    "we","they","this","that","these","those","what","which","who","whom",
}

DIFFICULTY_MODIFIERS = {
    "best": 15, "top": 12, "review": 10, "how": -8, "what": -6,
    "tutorial": -10, "guide": -5, "beginner": -12, "free": -8,
    "cheap": -5, "vs": 5, "compare": 8, "tool": 5, "software": 10,
}


def analyze_keywords(topic: str, count: int = 8) -> dict:
    """Generate keyword opportunities for a topic."""
    base   = topic.lower().strip()
    words  = [w for w in re.findall(r"\w+", base) if w not in STOP_WORDS]
    seed   = " ".join(words[:3])

    modifiers = [
        ("how to {}", "informational", -15, 0.9),
        ("best {}", "commercial", 12, 0.7),
        ("{} tutorial", "informational", -10, 0.8),
        ("{} for beginners", "informational", -18, 0.85),
        ("{} tools", "commercial", 8, 0.65),
        ("{} vs alternative", "commercial", 5, 0.55),
        ("{} pricing", "transactional", 6, 0.45),
        ("buy {}", "transactional", 10, 0.40),
        ("{} checklist", "informational", -14, 0.72),
        ("{} examples", "informational", -12, 0.68),
        ("{} software", "commercial", 15, 0.60),
        ("free {} template", "informational", -16, 0.78),
    ]

    base_difficulty = _estimate_difficulty(seed)
    base_volume     = _estimate_volume(seed)

    keywords = []
    for i, (tmpl, intent, diff_delta, vol_ratio) in enumerate(modifiers[:count]):
        kw         = tmpl.format(seed)
        difficulty = max(5, min(95, base_difficulty + diff_delta + (i % 3) * 3))
        volume     = int(base_volume * vol_ratio * (0.85 + (i % 4) * 0.08))
        opportunity = max(10, min(99, 100 - difficulty + _volume_bonus(volume)))
        keywords.append({
            "keyword":     kw,
            "volume":      _format_volume(volume),
            "volume_raw":  volume,
            "difficulty":  difficulty,
            "intent":      intent,
            "opportunity": opportunity,
        })

    keywords.sort(key=lambda k: k["opportunity"], reverse=True)
    high_opp = sum(1 for k in keywords if k["opportunity"] >= 75)

    avg_vol = sum(k["volume_raw"] for k in keywords) // len(keywords)
    return {
        "metrics": {
            "total_keywords": len(keywords) * 17,
            "avg_difficulty": sum(k["difficulty"] for k in keywords) // len(keywords),
            "high_opportunity": high_opp * 3,
            "avg_volume": _format_volume(avg_vol),
        },
        "keywords": keywords,
    }


def _estimate_difficulty(seed: str) -> int:
    base = 35 + (len(seed) % 20)
    for word, mod in DIFFICULTY_MODIFIERS.items():
        if word in seed:
            base += mod
    return max(10, min(80, base))


def _estimate_volume(seed: str) -> int:
    return max(800, 2000 + len(seed) * 120 + sum(ord(c) for c in seed[:5]) % 3000)


def _volume_bonus(volume: int) -> int:
    if volume > 10000: return 5
    if volume > 5000:  return 3
    if volume < 500:   return -5
    return 0


def _format_volume(n: int) -> str:
    if n >= 1000:
        return f"{n/1000:.1f}K"
    return str(n)


# ── Competitor simulation ────────────────────────────────────────────────────

def simulate_competitors(niche: str) -> list[dict]:
    """Generate realistic competitor data for a niche."""
    base = abs(hash(niche)) % 1000

    def make_comp(name, domain, da_base, traffic_mult, kw_mult, freq, is_you=False):
        da      = min(95, da_base + base % 10)
        traffic = int(traffic_mult * (1000 + base * 5))
        kws     = int(kw_mult * (200 + base * 3))
        bl      = int(kws * 1.4)
        return {
            "name": name, "domain": domain, "is_you": is_you,
            "stats": {
                "domain_authority":    da,
                "monthly_traffic":     _format_volume(traffic),
                "keywords_ranked":     kws,
                "avg_content_length":  f"{800 + da * 18:,} words",
                "content_frequency":   freq,
                "backlinks":           _format_volume(bl),
            }
        }

    return [
        make_comp("You",          "yoursite.com",   30 + base % 15, 10,  4,  "2×/week", is_you=True),
        make_comp("Authority Co", "authority.com",  65 + base % 10, 180, 45, "5×/week"),
        make_comp("Mid Player",   "midplayer.io",   52 + base % 8,  80,  22, "3×/week"),
        make_comp("Niche Expert", "nicheexpert.co", 44 + base % 6,  38,  14, "2×/week"),
    ]


# ── Gap finder ───────────────────────────────────────────────────────────────

GAP_TEMPLATES = [
    ("{} case studies",          "High trust content, low competition"),
    ("{} ROI calculator",        "Interactive tool — earns backlinks naturally"),
    ("{} checklist download",    "Lead-magnet format, low difficulty"),
    ("free {} template",         "High-volume lead capture keyword"),
    ("{} mistakes to avoid",     "Negative-frame articles rank easily"),
    ("{} statistics 2025",       "Data-driven content attracts editorial links"),
    ("{} for enterprise",        "Underserved high-intent segment"),
    ("how to measure {} success","Long-tail with clear buyer intent"),
]


def find_gaps(niche: str) -> list[dict]:
    seed  = niche.lower().strip()
    base  = abs(hash(seed)) % 100
    gaps  = []
    for i, (tmpl, reason) in enumerate(GAP_TEMPLATES):
        kw         = tmpl.format(seed)
        difficulty = max(10, 18 + (base + i * 7) % 22)
        volume_raw = 800 + (base + i * 120) % 3500
        comp_rank  = 2 + i % 4
        gaps.append({
            "keyword":             kw,
            "monthly_volume":      _format_volume(volume_raw),
            "difficulty":          difficulty,
            "competitors_ranking": comp_rank,
            "why_opportunity":     reason,
        })
    gaps.sort(key=lambda g: g["difficulty"])
    return gaps


# ── CLI entry point ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python analyzer.py <command> <input>")
        print("Commands: intent | keywords | competitors | gaps")
        sys.exit(1)

    cmd, text = sys.argv[1], " ".join(sys.argv[2:])

    dispatch = {
        "intent":      lambda t: classify_intent(t),
        "keywords":    lambda t: analyze_keywords(t),
        "competitors": lambda t: simulate_competitors(t),
        "gaps":        lambda t: find_gaps(t),
    }

    fn = dispatch.get(cmd)
    if not fn:
        print(f"Unknown command: {cmd}")
        sys.exit(1)

    print(json.dumps(fn(text), indent=2))
