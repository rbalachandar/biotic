"""
Organelle System - Agent-based sub-cellular components

Each cell contains multiple organelles that "vote" on actions.
This mimics real biology where organelles coordinate cell behavior.
"""

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Dict, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from cell import CellType


class ActionType(Enum):
    """Types of actions a cell can take"""
    FIRE = "fire"                    # Neuron fires
    MOVE = "move"                    # Move randomly
    MOVE_TOWARD_FOOD = "move_toward"   # Move toward resources
    DIVIDE = "divide"                # Cell division
    DIFFERENTIATE = "differentiate"  # Change cell type
    ATTACK = "attack"                # Attack enemy
    TRANSFER = "transfer"            # Transfer energy
    CONSUME = "consume"              # Consume resources
    WAIT = "wait"                    # Do nothing


@dataclass
class ActionProposal:
    """An action proposed by an organelle"""
    action: ActionType
    priority: float  # 0-1, how strongly this organelle wants this
    reason: str     # Why this action is proposed
    metadata: Dict = None  # Additional info (target, direction, etc.)


class Organelle(ABC):
    """
    Base class for cellular organelles.

    Each organelle perceives the cell's state and proposes actions
    based on its specialized function (like real organelles).
    """

    def __init__(self, name: str):
        self.name = name
        self.activity_level = 1.0  # Can be modulated by genes/epigenetics

    @abstractmethod
    def perceive(self, cell, environment) -> Dict:
        """Gather information relevant to this organelle"""
        pass

    @abstractmethod
    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """Propose an action based on perception"""
        pass

    def __repr__(self):
        return f"{self.__class__.__name__}()"


def _get_cell_type_value(cell) -> str:
    """
    Get consistent cell type value as string.

    Handles both enum and string cell types for consistency.
    This allows the code to work regardless of how cell_type is stored.
    """
    if isinstance(cell.cell_type, str):
        return cell.cell_type
    return cell.cell_type.value


class NucleusOrganelle(Organelle):
    """
    The Nucleus manages genetic information and cell identity.
    It's the "decision maker" that considers long-term cell goals.
    """

    def __init__(self):
        super().__init__("Nucleus")

    def perceive(self, cell, environment) -> Dict:
        """Perceives cell's overall state and genetic potential"""
        return {
            "cell_type": cell.cell_type,
            "energy": cell.energy,
            "age": cell.age,
            "genome": cell.genome,
            "epigenome": cell.epigenome,
            "nearby_cells": environment.get("nearby_cells", []),
            "threats": environment.get("threats", []),
            "opportunities": environment.get("opportunities", []),
        }

    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """
        Nucleus considers: What does this cell type NEED to do?
        It's guided by the cell's genetic programming.
        """
        perception = self.perceive(cell, environment)
        cell_type = cell.cell_type
        cell_type_value = _get_cell_type_value(cell)  # Consistent string value

        # Check total population for density-dependent control
        all_cells_count = len(cell.bion._all_cells) if hasattr(cell, 'bion') else 0
        stem_count = sum(1 for c in perception["nearby_cells"] if _get_cell_type_value(c) == "stem")

        # Each cell type has different nuclear priorities
        if cell_type_value == "neuron":
            # Neurons: Fire when threshold reached
            if cell.membrane_potential > cell.firing_threshold:
                return ActionProposal(
                    action=ActionType.FIRE,
                    priority=0.9,
                    reason="Membrane potential exceeds threshold",
                    metadata={}
                )
            # Neurons: Seek connections (very important for survival)
            nearby_neurons = [c for c in perception["nearby_cells"]
                             if _get_cell_type_value(c) == "neuron"]
            nearby_unconnected = [n for n in nearby_neurons
                                  if n.id not in cell.synaptic_connections]
            if nearby_unconnected and len(nearby_unconnected) > 0:
                return ActionProposal(
                    action=ActionType.WAIT,
                    priority=0.8,  # Increased priority - seek connections actively
                    reason=f"Nearby neurons to connect ({len(nearby_unconnected)})",
                    metadata={"connect": True}
                )
            # Or divide when energy high (increased reproduction)
            if cell.energy > 150:
                division_gene = cell.get_gene_expression("division_rate")
                if random.random() < division_gene * 0.2:  # Increased to 20%
                    return ActionProposal(
                        action=ActionType.DIVIDE,
                        priority=0.7,  # Increased priority
                        reason="Neuron self-renewal",
                        metadata={}
                    )

        elif cell_type_value == "stem":
            # Stem cells: Balance self-renewal vs differentiation
            # Check BOTH local and global population (prevent overpopulation)
            nearby_stem_count = sum(1 for c in perception["nearby_cells"] if c.cell_type.value == "stem")

            # Check global population via Bion stats
            global_stats = cell.bion.get_cell_stats() if hasattr(cell, 'bion') else {}
            global_stem_count = global_stats.get("stem", 0)

            # Limit division based on BOTH local and global population
            if nearby_stem_count > 6 or global_stem_count > 15:
                return ActionProposal(
                    action=ActionType.WAIT,
                    priority=0.8,
                    reason=f"Too many stem cells (local:{nearby_stem_count}, global:{global_stem_count}), self-renewal suppressed",
                    metadata={"population_check": True, "local_count": nearby_stem_count, "global_count": global_stem_count}
                )

            # More conservative division with random chance
            if cell.energy > 100:  # Reduced threshold from 120
                division_gene = cell.get_gene_expression("division_rate")
                # Only propose division with some probability
                if random.random() < division_gene * 0.2:  # Reduced to 20% chance
                    return ActionProposal(
                        action=ActionType.DIVIDE,
                        priority=division_gene * 0.5,  # Much lower priority
                        reason=f"Energy sufficient, division chance: {division_gene * 0.2:.2f}",
                        metadata={}
                    )
            # Check differentiation signals
            patches = environment.get("patches", [])
            antibody_patches = [p for p in patches if p.resource_type == "antibody"]
            # Count WBCs manually
            wbc_count = sum(1 for c in perception["nearby_cells"] if c.cell_type.value == "wbc")
            if antibody_patches and wbc_count < 3:
                return ActionProposal(
                    action=ActionType.DIFFERENTIATE,
                    priority=0.8,
                    reason="Antibody patch + low WBC count",
                    metadata={"target_type": "wbc"}  # String instead of enum
                )

        elif cell_type_value == "wbc":
            # WBCs: Hunt cancer relentlessly
            threats = [c for c in perception["nearby_cells"]
                      if c.cell_type.value == "cancer"]
            if threats:
                aggression = cell.get_gene_expression("aggression")
                return ActionProposal(
                    action=ActionType.ATTACK,
                    priority=0.9 * aggression,
                    reason=f"Target detected: {len(threats)} cancer cells",
                    metadata={"target": threats[0]}
                )
            else:
                return ActionProposal(
                    action=ActionType.MOVE,
                    priority=0.7,
                    reason="Patrolling for threats",
                    metadata={}
                )

        elif cell_type_value == "rbc":
            # RBCs: Transfer energy to hungry cells
            hungry = [c for c in perception["nearby_cells"]
                     if c.energy < 50 and c != cell]
            if hungry and cell.energy > 70:
                capacity = cell.get_gene_expression("capacity")
                return ActionProposal(
                    action=ActionType.TRANSFER,
                    priority=0.8 * capacity,
                    reason=f"{len(hungry)} hungry cells nearby",
                    metadata={"recipients": hungry}
                )

        elif cell_type_value == "cancer":
            # Cancer: Grow and consume aggressively
            aggression = cell.get_gene_expression("reproduction_rate")
            if cell.energy > 70:
                return ActionProposal(
                    action=ActionType.DIVIDE,
                    priority=0.95 * aggression,
                    reason="Cancer driving force: reproduce",
                    metadata={}
                )
            # Always seek food
            return ActionProposal(
                action=ActionType.MOVE_TOWARD_FOOD,
                priority=0.8,
                reason="Seeking resources for growth",
                metadata={}
            )

        # Default: conserve energy
        return ActionProposal(
            action=ActionType.WAIT,
            priority=0.3,
            reason="No urgent biological imperative",
            metadata={}
        )


class MitochondriaOrganelle(Organelle):
    """
    Mitochondria manage energy metabolism.
    They're the "energy accountants" - only allow actions if affordable.
    """

    def __init__(self):
        super().__init__("Mitochondria")

    def perceive(self, cell, environment) -> Dict:
        """Assess energy state"""
        return {
            "energy": cell.energy,
            "metabolic_efficiency": cell.get_gene_expression("efficiency"),
            "basal_cost": cell._calculate_basal_cost(),
            "available_patches": environment.get("patches", []),
        }

    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """
        Mitochondria propose actions based on energy:
        - Low energy: seek food
        - High energy: allow expensive actions (division, attack)
        """
        perception = self.perceive(cell, environment)
        energy = perception["energy"]
        efficiency = perception["metabolic_efficiency"]

        # Energy crisis - must find food
        if energy < 40:
            patches = perception["available_patches"]
            food_patches = [p for p in patches
                           if p.resource_type in ["knowledge", "growth"]]
            if food_patches:
                return ActionProposal(
                    action=ActionType.MOVE_TOWARD_FOOD,
                    priority=1.0 - (energy / 100),  # Lower energy = higher priority
                    reason=f"Energy crisis: {energy:.1f}",
                    metadata={"target": food_patches[0]}
                )

        # Energy warning - veto expensive actions
        elif energy < 60:
            # Negative priority = veto
            return ActionProposal(
                action=ActionType.WAIT,
                priority=-0.5,
                reason=f"Energy too low for activity: {energy:.1f}",
                metadata={"veto": True}
            )

        # Good energy - allow activities
        return None  # No objection, mitochondria happy


class MembraneOrganelle(Organelle):
    """
    The cell membrane handles sensing and communication.
    It's the "sensory organ" - detects signals and molecules.
    """

    def __init__(self):
        super().__init__("Membrane")

    def perceive(self, cell, environment) -> Dict:
        """Detect environmental signals"""
        return {
            "nearby_patches": environment.get("patches", []),
            "nearby_cells": environment.get("nearby_cells", []),
            "signals": environment.get("signals", {}),
            "crowding": len(environment.get("nearby_cells", [])),
        }

    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """
        Membrane proposes based on sensory input:
        - Detect crowding → move away
        - Detect signals → respond chemotactically
        - Detect patches → consume or move toward
        """
        perception = self.perceive(cell, environment)

        # Crowding response
        if perception["crowding"] > 8:
            crowding_gene = cell.get_gene_expression("aggression")
            if crowding_gene < 0.5:
                return ActionProposal(
                    action=ActionType.MOVE,
                    priority=0.7,
                    reason=f"Too crowded: {perception['crowding']} cells nearby",
                    metadata={"away_from_center": True}
                )

        # Check for nearby patches - consume if close enough
        patches = perception["nearby_patches"]
        for patch in patches:
            # Calculate distance to patch
            dist = ((cell.x - patch.x)**2 + (cell.y - patch.y)**2)**0.5
            if dist < 80:  # Increased from 30 - easier to consume
                return ActionProposal(
                    action=ActionType.CONSUME,
                    priority=0.9,  # High priority - consume when possible
                    reason=f"Patch nearby ({patch.resource_type}) at {dist:.0f}px",
                    metadata={"patch": patch}
                )

        # Chemotaxis - move toward relevant patches if not close enough
        cell_type_value = _get_cell_type_value(cell)

        if cell_type_value == "neuron":
            synapse_patches = [p for p in patches if p.resource_type == "synapse"]
            if synapse_patches:
                plasticity = cell.get_gene_expression("plasticity")
                return ActionProposal(
                    action=ActionType.MOVE_TOWARD_FOOD,
                    priority=0.6 * plasticity,
                    reason=f"Synapse patch detected ({len(synapse_patches)})",
                    metadata={"target": synapse_patches[0]}
                )
        elif cell_type_value == "cancer":
            all_patches = [p for p in patches
                          if p.resource_type in ["knowledge", "growth"]]
            if all_patches:
                return ActionProposal(
                    action=ActionType.MOVE_TOWARD_FOOD,
                    priority=0.8,
                    reason=f"Resource detected ({len(all_patches)})",
                    metadata={"target": all_patches[0]}
                )
        elif cell_type_value in ("stem", "wbc", "rbc"):
            # All cells can consume knowledge and growth patches
            food_patches = [p for p in patches if p.resource_type in ["knowledge", "growth", "synapse"]]
            if food_patches:
                return ActionProposal(
                    action=ActionType.MOVE_TOWARD_FOOD,
                    priority=0.7,
                    reason=f"Food patch detected ({len(food_patches)})",
                    metadata={"target": food_patches[0]}
                )

        return None  # No sensory-driven imperative


class RibosomeOrganelle(Organelle):
    """
    Ribosomes manage protein synthesis and repair.
    They're the "maintenance crew" - handle wear and tear.
    """

    def __init__(self):
        super().__init__("Ribosome")

    def perceive(self, cell, environment) -> Dict:
        """Assess cell health and damage"""
        return {
            "age": cell.age,
            "energy": cell.energy,
            "damage": getattr(cell, 'damage', 0),
            "last_action": getattr(cell, 'last_action', ''),
        }

    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """
        Ribosomes focus on maintenance:
        - Old cell → repair
        - Damaged → rest
        """
        perception = self.perceive(cell, environment)

        # Old cells need more maintenance
        if perception["age"] > 150:
            return ActionProposal(
                action=ActionType.WAIT,
                priority=0.6,
                reason=f"Age-related maintenance ({perception['age']} cycles)",
                metadata={"repair": True}
            )

        return None  # No maintenance issues


class EndoplasmicReticulumOrganelle(Organelle):
    """
    ER handles protein folding and modification.
    It's the "quality control" - ensures proper gene expression.
    """

    def __init__(self):
        super().__init__("EndoplasmicReticulum")

    def perceive(self, cell, environment) -> Dict:
        """Monitor gene expression and epigenetic state"""
        return {
            "genome": cell.genome,
            "epigenome": cell.epigenome,
            "gene_expressions": {
                "efficiency": cell.get_gene_expression("efficiency"),
                "aggression": cell.get_gene_expression("aggression"),
                "exploration": cell.get_gene_expression("exploration"),
            }
        }

    def propose_action(self, cell, environment) -> Optional[ActionProposal]:
        """
        ER monitors genetic/epigenetic state and can propose:
        - Epigenetic updates
        - Gene expression changes based on environment
        """
        perception = self.perceive(cell, environment)

        # Check for stress response
        environment = environment.get("signals", {})
        if environment.get("stress", 0) > 0.7:
            return ActionProposal(
                action=ActionType.WAIT,
                priority=0.7,
                reason="Stress response - conserving energy",
                metadata={"epigenetic_update": "stress_response"}
            )

        return None
