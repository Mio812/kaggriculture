"""
market.py

Economic market intelligence for Kaggriculture AI.

Uses current prices plus recent market history
to avoid blindly selling every positive-price item.

Author: Jocelyn C. Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from statistics import mean


class Market:

    def __init__(self, parser):

        self.parser = parser

        self.prices = getattr(
            parser,
            "prices",
            {},
        ) or {}

        self.inventory = getattr(
            parser,
            "inventory",
            {},
        ) or {}

        self.shed = getattr(
            parser,
            "shed",
            {},
        ) or {}

    # ---------------------------------------------------------
    # PRICE
    # ---------------------------------------------------------

    def current_price(self, item: str) -> float:

        try:
            return float(
                self.prices.get(item, 0)
            )
        except (TypeError, ValueError):
            return 0.0

    # ---------------------------------------------------------
    # STATISTICS
    # ---------------------------------------------------------

    def average_price(self) -> float:

        values = [
            self.current_price(k)
            for k in self.prices
            if self.current_price(k) > 0
        ]

        if not values:
            return 0.0

        return mean(values)

    def highest_price(self):

        if not self.prices:
            return None, 0

        item = max(
            self.prices,
            key=self.prices.get,
        )

        return item, self.current_price(item)

    def lowest_price(self):

        if not self.prices:
            return None, 0

        item = min(
            self.prices,
            key=self.prices.get,
        )

        return item, self.current_price(item)

    # ---------------------------------------------------------
    # CROP
    # ---------------------------------------------------------

    def best_crop(self):

        crops = (
            "WHEAT",
            "CARROT",
            "TOMATO",
            "STRAWBERRY",
            "MELON",
        )

        available = {
            crop: self.current_price(crop)
            for crop in crops
        }

        if not available:
            return "WHEAT"

        return max(
            available,
            key=available.get,
        )

    # ---------------------------------------------------------
    # SELLING
    # ---------------------------------------------------------

    def best_product_to_sell(self):

        if not self.shed:
            return None

        candidates = []

        for product, amount in self.shed.items():

            if amount is None or amount <= 0:
                continue

            price = self.current_price(product)

            if price > 0:
                candidates.append(
                    (product, price)
                )

        if not candidates:
            return None

        return max(
            candidates,
            key=lambda x: x[1],
        )[0]

    def should_sell(self, product: str) -> bool:
        """
        Conservative baseline.

        Do not sell simply because price > 0.
        Require a meaningful price signal.
        """

        current = self.current_price(product)

        if current <= 0:
            return False

        average = self.average_price()

        if average <= 0:
            return False

        # Sell when price is reasonably attractive.
        return current >= average * 1.05

    # ---------------------------------------------------------
    # BUYING
    # ---------------------------------------------------------

    def should_buy_wheat(self) -> bool:

        price = self.current_price("WHEAT")

        return 0 < price < 100

    def should_buy_fertilizer(self) -> bool:

        price = self.current_price("FERTILIZER")

        return 0 < price < 60

    def should_buy_seed(self, crop: str) -> bool:

        price = self.current_price(crop)

        average = self.average_price()

        if price <= 0 or average <= 0:
            return False

        return price > average

    # ---------------------------------------------------------
    # PRICE SIGNALS
    # ---------------------------------------------------------

    def is_high_price(self, product: str) -> bool:

        current = self.current_price(product)
        average = self.average_price()

        return (
            average > 0
            and current >= average
        )

    def is_low_price(self, product: str) -> bool:

        current = self.current_price(product)
        average = self.average_price()

        return (
            average > 0
            and current < average
        )

    # ---------------------------------------------------------
    # MEMORY-AWARE SELL
    # ---------------------------------------------------------

    def is_good_sell_price(
        self,
        product: str,
        memory,
    ) -> bool:

        current = self.current_price(product)

        try:
            average = memory.average(product)
        except (AttributeError, TypeError):
            average = None

        if current <= 0:
            return False

        if average is None or average <= 0:
            return self.should_sell(product)

        return current >= average * 1.10

    # ---------------------------------------------------------
    # MEMORY-AWARE BUY
    # ---------------------------------------------------------

    def is_good_buy_price(
        self,
        product: str,
        memory,
    ) -> bool:

        current = self.current_price(product)

        try:
            average = memory.average(product)
        except (AttributeError, TypeError):
            average = None

        if current <= 0:
            return False

        if average is None or average <= 0:
            return False

        return current <= average * 0.90

    # ---------------------------------------------------------
    # SUMMARY
    # ---------------------------------------------------------

    def summary(self):

        item, price = self.highest_price()

        return {
            "highest": item,
            "highest_price": price,
            "average": self.average_price(),
            "best_crop": self.best_crop(),
        }
