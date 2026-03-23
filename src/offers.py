"""Offers catalog loading and recommendation helpers."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Offer:
    """Single PicPay offer item from catalog."""

    id: str
    name: str
    category: str
    description: str
    keywords: list[str]
    risk_level: str
    eligibility_criteria: list[str]


def load_offers_catalog(catalog_path: str | Path) -> list[Offer]:
    """Load offers catalog from JSON file."""
    path = Path(catalog_path)
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    offers = []
    for item in raw.get("offers", []):
        offers.append(
            Offer(
                id=item["id"],
                name=item["name"],
                category=item["category"],
                description=item["description"],
                keywords=item.get("keywords", []),
                risk_level=item.get("risk_level", "low"),
                eligibility_criteria=item.get("eligibility_criteria", []),
            )
        )
    return offers


def build_offer_text(offer: Offer) -> str:
    """Build a semantic text used to embed an offer."""
    keywords = ", ".join(offer.keywords)
    criteria = ", ".join(offer.eligibility_criteria)
    return (
        f"{offer.name}. Categoria: {offer.category}. "
        f"Descricao: {offer.description}. "
        f"Palavras-chave: {keywords}. "
        f"Risco: {offer.risk_level}. "
        f"Elegibilidade: {criteria}."
    )


def tokenize(text: str) -> set[str]:
    """Basic tokenization for explanation generation."""
    return set(re.findall(r"[a-zA-Z0-9_]+", text.lower()))


def score_to_fit(similarity: float) -> float:
    """Normalize cosine-like score from [-1, 1] to [0, 1]."""
    return max(0.0, min(1.0, (float(similarity) + 1.0) / 2.0))


def risk_penalty(risk_level: str, include_high_risk: bool) -> float:
    """Apply risk-aware penalty to keep recommendations responsible by default."""
    if risk_level == "high" and not include_high_risk:
        return 0.75
    if risk_level == "medium":
        return 0.95
    return 1.0


def build_safety_note(risk_level: str) -> str:
    """Return a safety message aligned with offer risk."""
    if risk_level == "high":
        return "Exigir simulacao de custos, CET e confirmacao de capacidade de pagamento."
    if risk_level == "medium":
        return "Mostrar simulacao de custos totais antes da adesao."
    return "Reforcar boas praticas de seguranca e leitura dos termos."


def build_cta(offer_id: str, offer_name: str) -> str:
    """Return a concise business CTA for each offer."""
    cta_by_offer = {
        "pix_parcelado": "Oferecer simulacao de parcelamento e valor total por prazo.",
        "pix_agendado": "Sugerir agenda automatica para contas recorrentes.",
        "cofrinho_objetivo": "Criar meta com aporte recorrente para objetivo informado.",
        "conta_rendimento": "Ativar saldo em conta para render automaticamente.",
        "cartao_gold_cashback": "Apresentar beneficios e elegibilidade do cartao Gold.",
        "modo_seguro_conta": "Guiar ativacao do modo seguro e alertas de transacao.",
        "emprestimo_pessoal": "Exibir proposta com CET, parcelas e alternativas menos arriscadas.",
        "seguro_carteira": "Apresentar cobertura contra fraude e roubo de celular.",
    }
    return cta_by_offer.get(offer_id, f"Apresentar detalhes e elegibilidade de {offer_name}.")


def build_why(user_text: str, goal: str, offer: Offer) -> str:
    """Generate explanation based on keyword overlap plus semantic signal."""
    user_tokens = tokenize(f"{user_text} {goal}")
    overlap = [kw for kw in offer.keywords if kw.lower() in user_tokens]

    if overlap:
        overlap_text = ", ".join(overlap[:3])
        return f"Perfil e objetivo indicam aderencia com: {overlap_text}."

    return "Oferta escolhida por alta proximidade semantica com perfil e objetivo."


def rank_offers(
    query_embedding: np.ndarray,
    offers: list[Offer],
    offer_embeddings: np.ndarray,
    user_text: str,
    goal: str,
    top_k: int,
    include_high_risk: bool,
) -> list[dict]:
    """Rank offers using semantic similarity with responsible risk handling."""
    if not offers or offer_embeddings.size == 0:
        return []

    similarities = np.dot(offer_embeddings, query_embedding)
    ranked = []

    for idx, sim in enumerate(similarities):
        offer = offers[idx]
        fit = score_to_fit(float(sim)) * \
            risk_penalty(offer.risk_level, include_high_risk)
        ranked.append(
            {
                "offer_id": offer.id,
                "offer_name": offer.name,
                "category": offer.category,
                "risk_level": offer.risk_level,
                "fit_score": round(max(0.0, min(1.0, fit)), 4),
                "why": build_why(user_text, goal, offer),
                "cta": build_cta(offer.id, offer.name),
                "safety_note": build_safety_note(offer.risk_level),
                "eligibility_criteria": offer.eligibility_criteria,
            }
        )

    ranked.sort(key=lambda item: item["fit_score"], reverse=True)
    return ranked[: max(1, top_k)]
