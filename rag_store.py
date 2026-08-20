"""
RAG knowledge base.

Holds the actual source facts used in the data story (Section 2 of
logistics_ai_solution.md) as short, citable chunks, and retrieves the
most relevant ones for a user question via TF-IDF cosine similarity.

Pure Python implementation (stdlib only) - no scikit-learn/scipy
dependency, so nothing here can hit native-extension install issues.
"""
import re
import math
from collections import Counter

DOCUMENTS = [
    {
        "id": "tga_q1_2026",
        "source": "Transport General Authority, Q1 2026 delivery statistics",
        "text": ("Saudi Arabia recorded over 118 million delivery orders in Q1 2026, "
                 "a 49 percent year-on-year increase. Riyadh region accounted for the "
                 "largest share of total orders at 44.0 percent, followed by Makkah "
                 "Region at 22.21 percent and Eastern Region at 16.23 percent."),
    },
    {
        "id": "tga_q3_2025",
        "source": "Transport General Authority, Q3 2025 delivery statistics",
        "text": ("More than 103 million delivery orders were executed in Q3 2025, a 40 "
                 "percent year-on-year increase. Riyadh region contributed 42.96 percent "
                 "of all executed orders that quarter, followed by Makkah at 22.42 percent "
                 "and Eastern Province at 15.77 percent."),
    },
    {
        "id": "gastat_2024",
        "source": "GASTAT Warehousing and Logistics Statistics 2024",
        "text": ("The number of activated logistics centers in Saudi Arabia reached 23 "
                  "in 2024, with a total area of 34.6 million square meters, up from 22 "
                  "centers in 2023. Makkah Region recorded the largest total area at 20.4 "
                  "million square meters, distributed across six logistics centers."),
    },
    {
        "id": "dhl_naqel",
        "source": "Company announcements, Nov 2025",
        "text": ("DHL Supply Chain committed EUR 130 million to build a 78,000 square "
                  "meter regional logistics hub in Riyadh's Special Integrated Logistics "
                  "Zone. Naqel Express expanded its micro-fulfillment center network to "
                  "15 locations across the Kingdom to support same-day deliveries."),
    },
    {
        "id": "knight_frank_2025",
        "source": "Knight Frank KSA Industrial & Logistics Review, Autumn 2025",
        "text": ("Warehouse space for rent in Riyadh averages SAR 208 to 238 per square "
                  "meter per year for modern logistics stock, with occupancy at 97 to 98 "
                  "percent and rents rising 9 to 16 percent year on year."),
    },
    {
        "id": "bahri_route_opt",
        "source": "Bahri last-mile route optimization acquisition",
        "text": ("A local technology startup specializing in last-mile route optimization, "
                  "acquired by Bahri, improved delivery efficacy by an estimated 35 percent."),
    },
    {
        "id": "national_address_mandate",
        "source": "TGA National Address Mandate, effective Jan 1 2026",
        "text": ("From January 1, 2026, parcel delivery companies must ensure a valid "
                  "National Address short code (eight-character alphanumeric) is included "
                  "on all shipments delivered within Saudi Arabia."),
    },
    {
        "id": "silz_modon",
        "source": "SILZ / MODON facility information",
        "text": ("Riyadh Integrated (SILZ) is located 8km from King Khalid International "
                  "Airport. MODON operates the First, Second, and Third Industrial Cities "
                  "in Riyadh, plus Sudair Industrial City north of the capital on the "
                  "Qassim road."),
    },
    {
        "id": "rural_last_mile",
        "source": "Saudi Arabia Last Mile Delivery Market Report, 2026",
        "text": ("Al-Jouf, Arar, Asir, Jazan, and Najran together account for fewer than "
                  "10 percent of national e-commerce orders, forcing carriers onto 200km "
                  "spokes with single-digit stops per route."),
    },
]


def _tokenize(text):
    return re.findall(r"[a-zA-Z]+", text.lower())


class RagStore:
    def __init__(self, documents=DOCUMENTS):
        self.documents = documents
        self.doc_tf = [Counter(_tokenize(d["text"])) for d in documents]
        n = len(documents)
        vocab = set(w for tf in self.doc_tf for w in tf)
        self.idf = {
            w: math.log((n + 1) / (sum(1 for tf in self.doc_tf if w in tf) + 1)) + 1
            for w in vocab
        }

    def _vector(self, tf):
        return {w: c * self.idf.get(w, 0.0) for w, c in tf.items()}

    @staticmethod
    def _cosine(v1, v2):
        common = set(v1) & set(v2)
        num = sum(v1[w] * v2[w] for w in common)
        d1 = math.sqrt(sum(x * x for x in v1.values()))
        d2 = math.sqrt(sum(x * x for x in v2.values()))
        return num / (d1 * d2) if d1 and d2 else 0.0

    def retrieve(self, query, top_k=3):
        q_vec = self._vector(Counter(_tokenize(query)))
        scored = [
            (self._cosine(q_vec, self._vector(tf)), i)
            for i, tf in enumerate(self.doc_tf)
        ]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {**self.documents[i], "score": round(sim, 3)}
            for sim, i in scored[:top_k] if sim > 0
        ]


if __name__ == "__main__":
    store = RagStore()
    for r in store.retrieve("why is Riyadh warehouse space expensive"):
        print(f"[{r['score']}] {r['source']}: {r['text'][:80]}...")
