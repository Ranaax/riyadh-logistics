"""
Advisor Agent: RAG + Tool Use (Gemini).

- RAG: retrieves grounded source snippets (rag_store.py) before answering,
  so factual claims about the market are cited, not generated from nothing.
- Agent/tool-use: exposes compute_gap_score as a callable tool so the model
  can score a specific candidate site a user asks about, instead of
  guessing a number in text. Uses Gemini's automatic function calling.

Requires a GEMINI_API_KEY environment variable to actually generate
answers. Without one, or if the Gemini call fails, `answer()` still returns
the retrieved sources and a formatted (non-LLM) fallback.
Optional: GEMINI_MODEL to pick another model without editing code.

Get a free API key at: https://aistudio.google.com/apikey
"""
import os
from rag_store import RagStore
from gap_score import compute_gap_score_for_point, compute_gap_scores

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM_PROMPT = (
    "You are a logistics site-selection advisor for Riyadh, Saudi Arabia. "
    "Answer using ONLY the provided source snippets and tool results - do not "
    "invent statistics. Always mention which source backs a factual claim. "
    "If the user asks about a specific candidate location (has coordinates), "
    "call compute_gap_score. If the user asks where to open a brand-new site "
    "or which area has no coverage at all, call get_top_gap_locations. If the "
    "user asks about a district that is already near a branch but might need "
    "more capacity (e.g. 'is King Fahd oversaturated', 'where should we add "
    "capacity rather than a new site'), call get_capacity_opportunities "
    "instead - these are a different recommendation (expand existing branch) "
    "from a coverage gap (open a new site), and should not be conflated."
)


def compute_gap_score(lat: float, lon: float, demand_weight: float = 0.7) -> dict:
    """Compute the logistics gap score for a candidate site in Riyadh.

    Args:
        lat: Latitude of the candidate site.
        lon: Longitude of the candidate site.
        demand_weight: Relative demand weight from 0 to 1, default 0.7.

    Returns:
        A dict with nearest_supply, distance_km, gap_score, and category:
        "coverage_gap" (no branch within the 5km service radius, and enough
        demand to justify a new site), "low_priority" (also no branch
        within range, but demand is too low to act on - being far doesn't
        matter if there's barely any demand there), "capacity_opportunity"
        (reachable but demand is high), or "well_served" (reachable, not
        high-demand).
    """
    return compute_gap_score_for_point(lat, lon, demand_weight)


def get_top_gap_locations(top_n: int = 5) -> list:
    """Get the highest-priority Riyadh districts for a NEW micro-fulfillment
    site - places with no branch within the service radius at all.

    Use this whenever the user asks a general question like "where should we
    build next", "what's the most underserved area", or "which location
    needs it most" - rather than guessing an answer from market commentary.
    Do NOT use this for districts that already have a nearby branch but high
    demand - that's a capacity question, use get_capacity_opportunities.

    Args:
        top_n: How many top-ranked districts to return, default 5.

    Returns:
        A list of dicts, each with name, gap_score, nearest_supply, and
        distance_km, ordered from highest to lowest priority.
    """
    df = compute_gap_scores()
    df = df[df["category"] == "coverage_gap"].head(top_n)
    return df[["name", "gap_score", "nearest_supply", "distance_km"]].to_dict("records")


def get_capacity_opportunities(top_n: int = 5) -> list:
    """Get Riyadh districts that already have a branch within the service
    radius but whose demand is high enough that the branch may be undersized
    - candidates for EXPANDING capacity, not opening a new site.

    Use this for questions like "where might an existing branch be
    oversaturated", "which served areas still need more capacity", or
    "where should we add capacity rather than build new". Do NOT use this
    for districts with no nearby branch at all - that's get_top_gap_locations.

    Args:
        top_n: How many districts to return, default 5.

    Returns:
        A list of dicts, each with name, demand_weight, nearest_supply, and
        distance_km, ordered by demand_weight (highest first) since distance
        isn't the driving signal for this category.
    """
    df = compute_gap_scores()
    df = df[df["category"] == "capacity_opportunity"].head(top_n)
    return df[["name", "demand_weight", "nearest_supply", "distance_km"]].to_dict("records")


class Advisor:
    def __init__(self):
        self.rag = RagStore()

    def _build_context(self, question):
        sources = self.rag.retrieve(question, top_k=3)
        context = "\n\n".join(f"[{s['source']}]: {s['text']}" for s in sources)
        return sources, context

    def _fallback(self, question, context, reason):
        df = compute_gap_scores()
        top_gaps = df[df["category"] == "coverage_gap"].head(3)
        top_capacity = df[df["category"] == "capacity_opportunity"].head(3)
        return (
            f"[{reason} - showing retrieval + tool pipeline output directly]\n\n"
            f"Top retrieved sources for: \"{question}\"\n{context}\n\n"
            f"Top coverage gaps (candidates for a new site):\n"
            f"{top_gaps[['name','gap_score','nearest_supply']].to_string(index=False)}\n\n"
            f"Top capacity opportunities (already near a branch, high demand):\n"
            f"{top_capacity[['name','demand_weight','nearest_supply']].to_string(index=False)}"
        )

    def answer(self, question):
        sources, context = self._build_context(question)
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return self._fallback(question, context, "No GEMINI_API_KEY set"), sources

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            chat = client.chats.create(
                model=MODEL,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=[compute_gap_score, get_top_gap_locations, get_capacity_opportunities],
                ),
            )
            prompt = f"Source snippets:\n{context}\n\nUser question: {question}"
            response = chat.send_message(prompt)
            return response.text, sources
        except Exception as e:
            print(f"Gemini call failed ({MODEL}): {e}")
            return self._fallback(question, context, "The AI model is unavailable right now"), sources


if __name__ == "__main__":
    advisor = Advisor()
    answer, sources = advisor.answer("Why is warehouse space in Riyadh expensive right now?")
    print(answer)
