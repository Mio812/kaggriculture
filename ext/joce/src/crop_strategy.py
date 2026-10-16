"""
crop_strategy.py

Intelligent crop selection for the Kaggriculture AI Agent.

Chooses the most profitable crop while considering:

- Market prices
- Seed cost
- Yield
- Growth duration
- Remaining season length

Author: Jocelyn Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from src.crops import CROPS


class CropStrategy:
    """
    Crop recommendation engine.
    """

    def __init__(self, parser):
        self.parser = parser
        self.market = getattr(parser, "prices", {})

    # -----------------------------------------------------
    # Basic Profit
    # -----------------------------------------------------

    def expected_profit(self, crop: str) -> float:
        """
        Estimate total profit from planting one crop.
        """

        info = CROPS[crop]

        price = self.market.get(
            crop,
            info.base_price,
        )

        revenue = price * info.max_yield
        cost = info.seed_cost

        return revenue - cost

    # -----------------------------------------------------
    # Profit per Day
    # -----------------------------------------------------

    def crop_score(self, crop: str) -> float:
        """
        Profit normalized by growth duration.
        """

        info = CROPS[crop]

        profit = self.expected_profit(crop)

        growth_days = max(
            info.first_yield_day,
            1,
        )

        return profit / growth_days

    # -----------------------------------------------------
    # Season Adjustment
    # -----------------------------------------------------

    def adjusted_crop_score(self, crop: str) -> float:
        """
        Score a crop using the remaining days
        in the current 30-day season.
        """

        day = getattr(
            self.parser,
            "day",
            1,
        )

        remaining_days = max(
            30 - day,
            0,
        )

        return self.crop_score_with_remaining_days(
            crop,
            remaining_days,
        )

    # -----------------------------------------------------
    # Remaining Days Score
    # -----------------------------------------------------

    def crop_score_with_remaining_days(
        self,
        crop: str,
        remaining_days: int,
    ) -> float:
        """
        Score a crop while considering the remaining
        season length.
        """

        info = CROPS[crop]

        # The crop cannot mature before the season ends.
        if remaining_days < info.first_yield_day:
            return -1e9

        score = self.crop_score(crop)

        # Penalize slow crops near the end of the season.
        if remaining_days <= 5:

            if info.first_yield_day >= 10:
                score *= 0.20

            elif info.first_yield_day >= 8:
                score *= 0.50

        return score

    # -----------------------------------------------------
    # Ranking
    # -----------------------------------------------------

    def rank_crops(
        self,
        remaining_days: int | None = None,
    ):
        """
        Return all crops ranked from best to worst.
        """

        if remaining_days is None:

            remaining_days = max(
                30 - getattr(
                    self.parser,
                    "day",
                    1,
                ),
                0,
            )

        ranking = []

        for crop in CROPS:

            score = self.crop_score_with_remaining_days(
                crop,
                remaining_days,
            )

            ranking.append(
                (
                    crop,
                    score,
                )
            )

        ranking.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        return ranking

    # -----------------------------------------------------
    # Best Crop
    # -----------------------------------------------------

    def best_crop(
        self,
        remaining_days: int | None = None,
    ) -> str:
        """
        Return the highest-ranked crop.

        If no crop can mature before the end of the season,
        return the crop with the highest raw score rather
        than failing.
        """

        ranking = self.rank_crops(
            remaining_days,
        )

        if not ranking:
            return "WHEAT"

        # Prefer a crop that can actually mature.
        for crop, score in ranking:

            if score > -1e8:
                return crop

        # Fallback for extreme late-season cases.
        return max(
            CROPS,
            key=self.crop_score,
        )