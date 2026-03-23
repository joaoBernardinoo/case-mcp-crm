"""Tests for PicPay offers recommendation helpers."""

from pathlib import Path

import numpy as np

from src.offers import Offer, load_offers_catalog, rank_offers


def test_load_offers_catalog_from_file():
    """Catalog file should load all offer entries."""
    catalog_path = Path(__file__).resolve().parents[1] / "offers_catalog.json"

    offers = load_offers_catalog(catalog_path)

    assert len(offers) >= 8
    offer_ids = {offer.id for offer in offers}
    assert "pix_parcelado" in offer_ids
    assert "emprestimo_pessoal" in offer_ids


def test_rank_offers_applies_high_risk_penalty_by_default():
    """High-risk offers should receive score penalty when include_high_risk is false."""
    offers = [
        Offer(
            id="low_offer",
            name="Low Risk Offer",
            category="seguranca",
            description="Low risk option",
            keywords=["seguranca"],
            risk_level="low",
            eligibility_criteria=["conta_ativa"],
        ),
        Offer(
            id="high_offer",
            name="High Risk Offer",
            category="credito",
            description="High risk option",
            keywords=["credito"],
            risk_level="high",
            eligibility_criteria=["score_minimo"],
        ),
    ]

    query_embedding = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    offer_embeddings = np.array(
        [
            [1.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
        ],
        dtype=np.float32,
    )

    ranked_default = rank_offers(
        query_embedding=query_embedding,
        offers=offers,
        offer_embeddings=offer_embeddings,
        user_text="usuario quer seguranca",
        goal="evitar riscos",
        top_k=2,
        include_high_risk=False,
    )

    result_by_id = {item["offer_id"]: item for item in ranked_default}
    assert result_by_id["low_offer"]["fit_score"] > result_by_id["high_offer"]["fit_score"]


def test_rank_offers_can_include_high_risk_without_penalty():
    """High-risk offers should not be penalized when include_high_risk is true."""
    offers = [
        Offer(
            id="high_offer",
            name="High Risk Offer",
            category="credito",
            description="High risk option",
            keywords=["credito"],
            risk_level="high",
            eligibility_criteria=["score_minimo"],
        )
    ]

    query_embedding = np.array([1.0, 0.0], dtype=np.float32)
    offer_embeddings = np.array([[1.0, 0.0]], dtype=np.float32)

    ranked = rank_offers(
        query_embedding=query_embedding,
        offers=offers,
        offer_embeddings=offer_embeddings,
        user_text="preciso de credito",
        goal="dinheiro urgente",
        top_k=1,
        include_high_risk=True,
    )

    assert len(ranked) == 1
    assert ranked[0]["fit_score"] == 1.0


def test_rank_offers_returns_expected_fields_and_top_k():
    """Recommendation payload should keep contract fields and respect top_k."""
    offers = [
        Offer(
            id="offer_1",
            name="Offer 1",
            category="pagamento",
            description="desc 1",
            keywords=["contas"],
            risk_level="low",
            eligibility_criteria=["conta_ativa"],
        ),
        Offer(
            id="offer_2",
            name="Offer 2",
            category="poupanca",
            description="desc 2",
            keywords=["reserva"],
            risk_level="low",
            eligibility_criteria=["conta_ativa"],
        ),
        Offer(
            id="offer_3",
            name="Offer 3",
            category="seguro",
            description="desc 3",
            keywords=["protecao"],
            risk_level="low",
            eligibility_criteria=["conta_ativa"],
        ),
    ]

    query_embedding = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    offer_embeddings = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.8, 0.0, 0.0],
            [0.2, 0.0, 0.0],
        ],
        dtype=np.float32,
    )

    ranked = rank_offers(
        query_embedding=query_embedding,
        offers=offers,
        offer_embeddings=offer_embeddings,
        user_text="tenho contas recorrentes",
        goal="organizar pagamentos",
        top_k=2,
        include_high_risk=False,
    )

    assert len(ranked) == 2
    required_fields = {
        "offer_id",
        "offer_name",
        "category",
        "risk_level",
        "fit_score",
        "why",
        "cta",
        "safety_note",
        "eligibility_criteria",
    }

    for item in ranked:
        assert required_fields.issubset(item.keys())
        assert 0.0 <= item["fit_score"] <= 1.0
