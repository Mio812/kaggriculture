"""
actions.py

Converts planner decisions into valid Kaggriculture actions.

Author: Jocelyn Dumlao
Project: Kaggriculture-AI-Agent
"""

from __future__ import annotations

from src.constants import Action


class ActionBuilder:
    """
    Convert planner tasks into Kaggriculture-compatible actions.

    This builder supports:
    - movement
    - farming actions
    - planting
    - animal actions
    - market actions
    - land purchase
    - hiring
    - safe PASS fallback
    """

    # ---------------------------------------------------------
    # Valid movement commands
    # ---------------------------------------------------------

    MOVES = {
        Action.NORTH.value,
        Action.SOUTH.value,
        Action.EAST.value,
        Action.WEST.value,
    }

    # Market actions that do not require farmer movement.
    MARKET_ACTIONS = {
        "BUY_SEED",
        "BUY_PRODUCT",
        "BUY_ANIMAL",
        "SELL",
        "BUY_LAND",
        "HIRE",
    }

    # ---------------------------------------------------------
    # Movement
    # ---------------------------------------------------------

    @staticmethod
    def next_move(start, goal):
        """
        Return one movement step from start toward goal.

        Parameters
        ----------
        start : tuple[int, int] | None
            Current farmer position.

        goal : tuple[int, int] | None
            Target position.

        Returns
        -------
        str | None
            One of NORTH, SOUTH, EAST, WEST, or None.
        """

        if start is None or goal is None:
            return None

        try:
            sx, sy = start
            gx, gy = goal
        except (TypeError, ValueError):
            return None

        # Horizontal movement first.
        if sx < gx:
            return Action.EAST.value

        if sx > gx:
            return Action.WEST.value

        # Then vertical movement.
        if sy < gy:
            return Action.SOUTH.value

        if sy > gy:
            return Action.NORTH.value

        return None

    # ---------------------------------------------------------
    # Main Builder
    # ---------------------------------------------------------

    def build(self, task=None):
        """
        Convert a planner task into a Kaggle-compatible action.

        Supports:
        - planner dictionaries
        - Scheduler Task objects
        - None
        """

        if task is None:
            return self.pass_turn()

        # -----------------------------------------------------
        # Support dictionaries
        # -----------------------------------------------------

        if isinstance(task, dict):

            action = task.get("task")
            target = task.get("target")
            crop = task.get("crop")
            product = task.get("product")
            amount = task.get("amount")

            # Optional current position supplied by a task.
            position = task.get("position")

        # -----------------------------------------------------
        # Support Task dataclass / object
        # -----------------------------------------------------

        else:

            action = getattr(task, "action", None)
            target = getattr(task, "target", None)
            crop = getattr(task, "crop", None)
            product = getattr(task, "product", None)
            amount = getattr(task, "amount", None)
            position = getattr(task, "position", None)

        # -----------------------------------------------------
        # Normalize missing amount
        # -----------------------------------------------------

        if amount is None:
            amount = 1

        # -----------------------------------------------------
        # Movement to task target
        # -----------------------------------------------------
        #
        # If the task provides both a current position and a target,
        # move toward the target before performing the action.
        #
        # Market actions do not require farmer movement.
        # -----------------------------------------------------

        if (
            target is not None
            and position is not None
            and action not in self.MARKET_ACTIONS
        ):

            move = self.next_move(
                position,
                target,
            )

            if move is not None:

                return {
                    "farmer": [move],
                    "hands": [],
                    "market": [],
                }

        # =====================================================
        # MOVEMENT
        # =====================================================

        if action in self.MOVES:

            return {
                "farmer": [action],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # PASS
        # =====================================================

        if action == Action.PASS.value:

            return self.pass_turn()

        # =====================================================
        # WATER
        # =====================================================

        if action == Action.WATER.value:

            return {
                "farmer": [Action.WATER.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # HARVEST
        # =====================================================

        if action == Action.HARVEST.value:

            return {
                "farmer": [Action.HARVEST.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # FEED
        # =====================================================

        if action == Action.FEED.value:

            return {
                "farmer": [Action.FEED.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # CARE
        # =====================================================

        if action == Action.CARE.value:

            return {
                "farmer": [Action.CARE.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # FERTILIZE
        # =====================================================

        if action == Action.FERTILIZE.value:

            return {
                "farmer": [Action.FERTILIZE.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # COLLECT FERTILIZER
        # =====================================================

        if action == Action.COLLECT_FERTILIZER.value:

            return {
                "farmer": [
                    Action.COLLECT_FERTILIZER.value
                ],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # DIG
        # =====================================================

        if action == Action.DIG.value:

            return {
                "farmer": [Action.DIG.value],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # BUILD COOP
        # =====================================================

        if action == Action.BUILD_COOP.value:

            return {
                "farmer": [
                    Action.BUILD_COOP.value
                ],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # BUILD PASTURE
        # =====================================================

        if action == Action.BUILD_PASTURE.value:

            return {
                "farmer": [
                    Action.BUILD_PASTURE.value
                ],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # PLANT
        # =====================================================

        if action == Action.PLANT.value:

            crop = crop or "WHEAT"

            return {
                "farmer": [
                    Action.PLANT.value,
                    crop,
                ],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # PLACE
        # =====================================================

        if action == "PLACE":

            if not product:
                return self.pass_turn()

            return {
                "farmer": [
                    "PLACE",
                    product,
                    amount,
                ],
                "hands": [],
                "market": [],
            }

        # =====================================================
        # BUY SEED
        # =====================================================

        if action == "BUY_SEED":

            if not product:
                return self.pass_turn()

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    [
                        "BUY_SEED",
                        product,
                        amount,
                    ]
                ],
            }

        # =====================================================
        # BUY PRODUCT
        # =====================================================

        if action == "BUY_PRODUCT":

            if not product:
                return self.pass_turn()

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    [
                        "BUY_PRODUCT",
                        product,
                        amount,
                    ]
                ],
            }

        # =====================================================
        # BUY ANIMAL
        # =====================================================

        if action == "BUY_ANIMAL":

            if not product:
                return self.pass_turn()

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    [
                        "BUY_ANIMAL",
                        product,
                        amount,
                    ]
                ],
            }

        # =====================================================
        # SELL
        # =====================================================

        if action == "SELL":

            if not product:
                return self.pass_turn()

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    [
                        "SELL",
                        product,
                        amount,
                    ]
                ],
            }

        # =====================================================
        # BUY LAND
        # =====================================================

        if action == "BUY_LAND":

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    ["BUY_LAND"]
                ],
            }

        # =====================================================
        # HIRE
        # =====================================================

        if action == "HIRE":

            return {
                "farmer": ["PASS"],
                "hands": [],
                "market": [
                    ["HIRE"]
                ],
            }

        # =====================================================
        # UNKNOWN ACTION
        # =====================================================

        return self.pass_turn()

    # ---------------------------------------------------------
    # PASS TURN
    # ---------------------------------------------------------

    @staticmethod
    def pass_turn():

        return {
            "farmer": ["PASS"],
            "hands": [],
            "market": [],
        }