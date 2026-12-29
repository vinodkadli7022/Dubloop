"""Deterministic curated trend fixtures (clearly marked is_fixture=True)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.integrations.trends.base import NormalizedTrendItem


def fetch_fixture_trends() -> list[NormalizedTrendItem]:
    now = datetime.now(UTC)
    items = [
        (
            "fix-webb-exoplanets",
            "James Webb Space Telescope Exoplanet Atmospheres",
            "Webb uses infrared optics and transmission spectroscopy from the Sun-Earth L2 point with a five-layer sunshield and gold-coated hexagonal mirror segments to analyze distant planetary atmospheres.",
            "science",
            "https://science.nasa.gov/mission/webb/",
            2,
            {"source_note": "Curated fixture record — no fabricated search volume"},
        ),
        (
            "fix-solid-state-ev",
            "Solid-State Lithium Batteries in Electric Vehicles",
            "Solid-state cells replace flammable liquid electrolytes with solid ceramic, glass, or polymer conductors to reduce thermal runaway risk while managing lithium dendrites and solid-to-solid interfacial contact.",
            "technology",
            "https://www.energy.gov/eere/vehicles/batteries",
            5,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-deep-ocean-vents",
            "Hydrothermal Vent Ecosystems in the Deep Ocean",
            "Chemosynthetic microbes around deep-sea hydrothermal vents convert hydrogen sulfide and methane into energy without sunlight, anchoring specialized tube worm and crustacean food webs.",
            "nature",
            "https://oceanexplorer.noaa.gov/facts/hydrothermal.html",
            8,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-roman-concrete",
            "Self-Healing Chemistry of Ancient Roman Concrete",
            "Hot-mixed quicklime clasts inside ancient Roman marine concrete react with seawater over centuries to recrystallize and seal micro-cracks, explaining structures surviving two millennia.",
            "history",
            "https://dubloop.local/fixtures/roman-concrete",
            12,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-cricket-dls",
            "Duckworth-Lewis-Stern Method in Limited-Overs Cricket",
            "The DLS resource table calculates fair revised chase targets in rain-interrupted matches by modeling remaining overs and wickets in hand as a combined scoring resource percentage.",
            "sports",
            "https://dubloop.local/fixtures/dls-method",
            15,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-subduction-zones",
            "Pacific Ring of Fire Tectonic Subduction Zones",
            "Over 75 percent of Earth's active volcanoes sit along convergent boundaries around the Pacific plate where dense oceanic crust sinks beneath lighter continental plates.",
            "geography",
            "https://earthquake.usgs.gov/learn/glossary/",
            18,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-zero-knowledge-proofs",
            "Zero-Knowledge Proofs in Modern Cryptography",
            "Zero-knowledge protocols allow a prover to convince a verifier that a mathematical statement is true without revealing the underlying secret witness or private data.",
            "technology",
            "https://dubloop.local/fixtures/zk-proofs",
            6,
            {"source_note": "Curated fixture record"},
        ),
        (
            "fix-etymology-loans",
            "Everyday English Loanwords from Arabic and Sanskrit",
            "Words such as algebra, zenith, algorithm, avatar, and jungle entered English through centuries of trade, scholarly translation, and cross-cultural contact.",
            "language",
            "https://dubloop.local/fixtures/loanwords",
            22,
            {"source_note": "Curated fixture record"},
        ),
    ]
    return [
        NormalizedTrendItem(
            external_id=ext_id,
            title=title,
            description=desc,
            source="dubloop_curated_fixture",
            source_url=url,
            observed_at=now - timedelta(hours=hours_ago),
            category=cat,
            source_metrics={},
            metadata=meta,
            is_fixture=True,
        )
        for ext_id, title, desc, cat, url, hours_ago, meta in items
    ]
