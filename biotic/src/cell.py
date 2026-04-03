"""
Biotic Cell Types

Autonomous biological cells with genomes and epigenetics.
Interact with LLM-generated environment (resource patches).

Each cell contains ORGANELLES (sub-agents) that vote on actions.
"""

import random
import math
import copy
from typing import Optional, Set, Dict
from enum import Enum

# Import genome, epigenetics, and config
from genome import Genome, Gene, GeneType, Chromosome, random_genome
from epigenetics import Epigenome, random_epigenome
from config import Config

# Import organelle system for agent-based sub-cellular decision making
from organelle import (
    Organelle, NucleusOrganelle, MitochondriaOrganelle,
    MembraneOrganelle, RibosomeOrganelle, EndoplasmicReticulumOrganelle,
    ActionProposal, ActionType
)

# Create default config instance
config = Config()


class CellType(Enum):
    """Biological cell types"""
    NEURON = "neuron"      # Process patterns, form connections
    STEM = "stem"          # Differentiate based on needs
    WBC = "wbc"            # Attack threats
    RBC = "rbc"            # Transport resources
    CANCER = "cancer"      # Consume, reproduce (threat)


class Cell:
    """
    Autonomous biological cell with genome and epigenome.

    Follows ONLY biological rules - NO TASKS.
    Interacts with environment (LLM-generated resources).

    **ORGANELLE SYSTEM:**
    Each cell contains 5 organelles (sub-agents) that vote on actions:
    - Nucleus: Genetic identity, long-term goals
    - Mitochondria: Energy management (can veto expensive actions)
    - Membrane: Sensory input, chemotaxis
    - Ribosomes: Maintenance and repair
    - Endoplasmic Reticulum: Gene expression quality control

    This is NOT a single "agent" - it's biological democracy!
    """

    def __init__(self, cell_id: str, cell_type: CellType, bion: 'Bion',
                 x: float = 500, y: float = 500,
                 genome: Optional[Genome] = None,
                 epigenome: Optional[Epigenome] = None):
        self.id = cell_id
        self.cell_type = cell_type
        self.bion = bion
        self.x = x
        self.y = y

        # Biological state (must be set before registering with Bion)
        self.energy = 100.0
        self.age = 0
        self.alive = True

        # Genome and Epigenome
        self.genome = genome if genome else self._create_genome()
        self.epigenome = epigenome if epigenome else random_epigenome()

        # ORGANELLES - Sub-agent system for cellular decision-making
        # Each organelle perceives and proposes actions; cell votes on action
        self.organelles: List[Organelle] = [
            NucleusOrganelle(),              # "Brain" - manages genetic identity
            MitochondriaOrganelle(),         # "Energy manager" - monitors ATP
            MembraneOrganelle(),             # "Sensory organ" - detects signals
            RibosomeOrganelle(),             # "Maintenance" - handles repair
            EndoplasmicReticulumOrganelle(), # "Quality control" - gene expression
        ]

        # Store last decision-making info for debugging
        self._last_organelle_votes: Dict[str, Optional[ActionProposal]] = {}

        # Cell-type specific state
        self.membrane_potential = -70.0
        self.synaptic_connections: Set[str] = set()
        self.last_fired = 0
        self.differentiation_potential = 1.0
        self.direction = random.uniform(0, 2 * math.pi)
        self.last_action = ""

        # Gene-derived traits (influenced by genome + epigenetics)
        self._update_traits()

        # Register with Bion AFTER all attributes are set
        bion.register_cell(self)

    def _calculate_basal_cost(self) -> float:
        """Calculate basal metabolic cost"""
        # Reduced cost to help population survival
        # Protect against division by zero
        efficiency = max(0.01, self.metabolic_efficiency)  # Minimum efficiency to prevent division by zero
        return 0.15 / efficiency

    def _create_genome(self) -> Genome:
        """Create genome with cell-type specific genes"""
        genome = random_genome()

        # Add cell-type specific genes
        if self.cell_type == CellType.NEURON:
            genome.add_chromosome(Chromosome("neural", [
                Gene("firing_threshold", GeneType.BEHAVIORAL, expression_level=0.5),
                Gene("synapse_formation", GeneType.STRUCTURAL, expression_level=0.6),
                Gene("plasticity", GeneType.BEHAVIORAL, expression_level=0.7),
            ]))
        elif self.cell_type == CellType.WBC:
            genome.add_chromosome(Chromosome("immune", [
                Gene("attack_power", GeneType.BEHAVIORAL, expression_level=0.7),
                Gene("detection_radius", GeneType.STRUCTURAL, expression_level=1.0),
                Gene("aggression", GeneType.BEHAVIORAL, expression_level=0.6),
            ]))
        elif self.cell_type == CellType.RBC:
            genome.add_chromosome(Chromosome("transport", [
                Gene("capacity", GeneType.STRUCTURAL, expression_level=1.0),
                Gene("efficiency", GeneType.METABOLIC, expression_level=0.8),
            ]))
        elif self.cell_type == CellType.CANCER:
            genome.add_chromosome(Chromosome("growth", [
                Gene("reproduction_rate", GeneType.BEHAVIORAL, expression_level=1.2),
                Gene("consumption_rate", GeneType.METABOLIC, expression_level=1.0),
                Gene("evasion", GeneType.BEHAVIORAL, expression_level=0.3),
            ]))
        elif self.cell_type == CellType.STEM:
            genome.add_chromosome(Chromosome("pluripotency", [
                Gene("differentiation_potential", GeneType.BEHAVIORAL, expression_level=1.0),
                Gene("division_rate", GeneType.BEHAVIORAL, expression_level=0.7),
                Gene("sensing", GeneType.STRUCTURAL, expression_level=0.8),
            ]))

        return genome

    def _update_traits(self):
        """Update traits based on genome and epigenetics"""
        # Get base expression from genome, modulated by epigenetics
        self.metabolic_efficiency = self.genome.get_trait_value("efficiency")
        self.movement_speed = self.genome.get_trait_value("speed")
        self.size = self.genome.get_trait_value("size")

        # Default consumption rate for all cells (ability to consume patches)
        self.consumption_rate = 5 * self.genome.get_trait_value("efficiency")

        # Cell-type specific traits
        if self.cell_type == CellType.NEURON:
            # Lower threshold = easier to fire (expressed value)
            base_threshold = self.genome.get_trait_value("firing_threshold")
            self.firing_threshold = -60 + (base_threshold * 20)  # -60 to -40 range
            self.synapse_formation_rate = self.genome.get_trait_value("synapse_formation")

        elif self.cell_type == CellType.WBC:
            self.attack_power = 15 * self.genome.get_trait_value("attack_power")
            self.detection_radius = 80 * self.genome.get_trait_value("detection_radius")
            self.aggression = self.genome.get_trait_value("aggression")

        elif self.cell_type == CellType.CANCER:
            self.reproduction_rate = self.genome.get_trait_value("reproduction_rate")
            # Cancer cells consume more aggressively
            self.consumption_rate = 10 * self.genome.get_trait_value("consumption_rate")

    def _consult_organelles(self, environment: Dict) -> Optional[ActionProposal]:
        """
        ORGANELLE VOTING SYSTEM

        Each organelle perceives the cell's state and proposes an action.
        The cell then uses weighted voting to decide.

        This is NOT a single "agent" deciding - it's a biological democracy!
        Multiple organelles with different priorities negotiate cell behavior.
        """
        proposals = {}

        # Each organelle proposes an action based on its specialty
        for organelle in self.organelles:
            proposal = organelle.propose_action(self, environment)
            if proposal:
                proposals[organelle.name] = proposal
                self._last_organelle_votes[organelle.name] = proposal

        # If no proposals, do nothing
        if not proposals:
            return ActionProposal(
                action=ActionType.WAIT,
                priority=0.1,
                reason="No organelle proposals",
                metadata={}
            )

        # WEIGHTED VOTING by organelle importance
        # Nucleus has strongest vote, but can be overruled by Mitochondria (energy veto)
        weights = {
            "Nucleus": 2.0,              # Strongest - genetic identity
            "Mitochondria": 3.0,         # Can VETO energy-expensive actions
            "Membrane": 1.0,              # Sensory input
            "Ribosome": 0.5,              # Maintenance (low priority normally)
            "EndoplasmicReticulum": 1.0,  # Gene expression
        }

        # Calculate weighted scores for each action
        action_scores = {}  # action -> (total_score, veto)

        for organelle_name, proposal in proposals.items():
            weight = weights.get(organelle_name, 1.0)
            action = proposal.action
            priority = proposal.priority

            # Check for veto (negative priority)
            if priority < 0:
                # Veto this action
                if action not in action_scores:
                    action_scores[action] = [0, True]  # [score, vetoed]
                else:
                    action_scores[action][1] = True  # Mark as vetoed
                continue

            # Add weighted score
            if action not in action_scores:
                action_scores[action] = [priority * weight, False]
            else:
                if not action_scores[action][1]:  # Not vetoed
                    action_scores[action][0] += priority * weight

        # Find best non-vetoed action
        best_action = None
        best_score = -float('inf')

        for action, (score, vetoed) in action_scores.items():
            if not vetoed and score > best_score:
                best_action = action
                best_score = score

        # Find proposal for best action to get reason/metadata
        winning_proposal = None
        for proposal in proposals.values():
            if proposal.action == best_action:
                winning_proposal = proposal
                break

        if not winning_proposal:
            return None

        # Create final decision with combined reasoning
        all_reasons = [p.reason for p in proposals.values() if p.action == best_action]
        combined_reason = f"{', '.join(all_reasons)} (organelle vote: {best_score:.1f})"

        return ActionProposal(
            action=best_action,
            priority=best_score,
            reason=combined_reason,
            metadata=winning_proposal.metadata or {}
        )

    def get_gene_expression(self, gene_name: str) -> float:
        """Get actual expression level considering epigenetics"""
        for chrom in self.genome.chromosomes.values():
            if gene_name in chrom.genes:
                gene = chrom.genes[gene_name]
                return self.epigenome.express_gene(gene, self.genome)
        return 0.5

    def _get_environment_for_organelles(self) -> Dict:
        """Gather environmental data for organelle perception"""
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 120)
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 100)

        # Count cell types for threat/opportunity assessment
        threats = [c for c in nearby_cells if c.cell_type.value == "cancer"]
        opportunities = []

        return {
            "nearby_cells": nearby_cells,
            "patches": nearby_patches,
            "threats": threats,
            "opportunities": opportunities,
            "signals": {
                "stress": 1.0 if self.energy < 30 or threats else 0.0,
                "crowding": len(nearby_cells) / 20.0,
                "abundance": len(nearby_patches) / 5.0,
            }
        }

    def live(self) -> Optional['Cell']:
        """
        Live according to biological rules via ORGANELLE VOTING.

        The cell is NOT a single agent - it's a multi-agent system!
        Each organelle proposes actions based on its specialty.
        Weighted voting determines the cell's action.

        This matches real biology where organelles coordinate cell behavior.
        """
        if not self.alive:
            return None

        # Update epigenetics based on environment
        self._update_epigenetics_from_environment()

        # GATHER environmental data for organelles
        environment = self._get_environment_for_organelles()

        # ORGANELLE VOTING - Let the sub-agents decide!
        decision = self._consult_organelles(environment)

        if not decision:
            # No decision made - wait
            self.last_action = "waiting (no organelle consensus)"
        else:
            # Execute the chosen action
            result = self._execute_action(decision)
            if result:
                return result

        # Common maintenance (influenced by metabolism)
        self.age += 1
        energy_cost = self._calculate_basal_cost()
        self.energy -= energy_cost

        # Neurons always try to form connections (very important for survival)
        if self.cell_type == CellType.NEURON and self.alive:
            self._neuron_form_connections()

        # Increased age limit to 600 for better population survival
        if self.energy <= 0 or self.age > 600:
            self.die()

        return None

    def _execute_action(self, decision: ActionProposal) -> Optional['Cell']:
        """Execute the action chosen by organelle voting"""
        action = decision.action
        metadata = decision.metadata or {}

        # Store decision reason for debugging
        self.last_action = decision.reason[:50]  # Truncate for display

        if action == ActionType.FIRE:
            return self._neuron_fire_with_synapses()
        elif action == ActionType.MOVE:
            self._wander()
        elif action == ActionType.MOVE_TOWARD_FOOD:
            target = metadata.get("target")
            if target:
                self._move_toward(target.x, target.y)
            else:
                self._wander()
        elif action == ActionType.DIVIDE:
            return self._divide()
        elif action == ActionType.DIFFERENTIATE:
            target_type_str = metadata.get("target_type", "wbc")
            target_type = self._get_cell_type_from_string(target_type_str)
            if target_type:
                return self._differentiate(target_type)
        elif action == ActionType.ATTACK:
            target = metadata.get("target")
            if target:
                self._attack_cell(target)
        elif action == ActionType.TRANSFER:
            recipients = metadata.get("recipients", [])
            if recipients:
                self._transfer_energy(recipients)
        elif action == ActionType.CONSUME:
            self._consume_patches()
        elif action == ActionType.WAIT:
            # NEURONS still form connections when waiting!
            if self.cell_type == CellType.NEURON:
                self._neuron_form_connections()
            self.last_action = decision.reason[:30]

        return None

    def _neuron_fire_with_synapses(self):
        """Neuron fires action potential and forms connections"""
        # Integrate inputs
        self.membrane_potential *= 0.9  # Decay

        # Input from patches
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 80)
        plasticity = self.get_gene_expression("plasticity")
        for patch in nearby_patches:
            if patch.resource_type in ["knowledge", "synapse"]:
                self.membrane_potential += patch.concentration * 10 * plasticity
                patch.concentration *= 0.95

        # Input from connected neurons
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 120)
        connected = [c for c in nearby_cells if c.id in self.synaptic_connections]
        for neuron in connected:
            if hasattr(neuron, 'last_fired') and neuron.last_fired == neuron.age:
                self.membrane_potential += 5

        # Actually fire
        self._fire_action_potential()

        # FORM SYNAPTIC CONNECTIONS after firing
        self._neuron_form_connections()

    def _neuron_form_connections(self):
        """Neurons form connections with nearby neurons"""
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 250)  # Increased from 150 - larger radius
        # Much higher rate for network formation - neurons NEED to connect!
        synapse_rate = 0.95 * self.synapse_formation_rate  # Increased from 0.8 - almost always connect
        for other in nearby_cells:
            if other.cell_type == CellType.NEURON and other.id != self.id:
                if random.random() < synapse_rate:
                    if other.id not in self.synaptic_connections:
                        self.synaptic_connections.add(other.id)
                        # Notify Bion of synapse formation
                        self.bion.notify_cell_event(self.id, "synapse_formed", {
                            "target_id": other.id,
                            "x": self.x, "y": self.y
                        })

    def _get_cell_type_from_string(self, type_str: str):
        """Convert string to CellType"""
        type_map = {
            "neuron": CellType.NEURON,
            "stem": CellType.STEM,
            "wbc": CellType.WBC,
            "rbc": CellType.RBC,
            "cancer": CellType.CANCER,
        }
        return type_map.get(type_str)

    def _neuron_fire(self):
        """Neuron fires action potential and may form connections"""
        # Integrate inputs before firing (neural computation!)
        self.membrane_potential *= 0.9  # Decay

        # Input from patches (modulated by plasticity gene)
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 80)
        plasticity = self.get_gene_expression("plasticity")
        for patch in nearby_patches:
            if patch.resource_type in ["knowledge", "synapse"]:
                self.membrane_potential += patch.concentration * 10 * plasticity
                patch.concentration *= 0.95

        # Input from connected neurons
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 120)
        connected = [c for c in nearby_cells if c.id in self.synaptic_connections]
        for neuron in connected:
            if hasattr(neuron, 'last_fired') and neuron.last_fired == neuron.age:
                self.membrane_potential += 5

        # Actually fire
        self._fire_action_potential()
        self.last_action = "fired (organelle vote)"

        # FORM SYNAPTIC CONNECTIONS (always try, not just when firing!)
        # Neurons constantly explore connections with nearby neurons
        synapse_rate = 0.15 * self.synapse_formation_rate
        for other in nearby_cells:
            if other.cell_type == CellType.NEURON and other.id != self.id:
                if random.random() < synapse_rate:
                    self.synaptic_connections.add(other.id)

        # Also fire if threshold reached
        if self.membrane_potential > self.firing_threshold:
            self._fire_action_potential()
            self.last_action = "fired (organelle vote)"
        else:
            self.last_action = f"integrating (V: {self.membrane_potential:.1f})"

    def _attack_cell(self, target):
        """Attack a target cell"""
        boost = getattr(self, '_attack_boost', 1.0)
        self._attack_boost = boost * 0.95
        damage = self.attack_power * self.get_gene_expression("attack_power") * boost
        target.energy -= damage
        self.energy -= 3
        # Notify Bion of attack event
        self.bion.notify_cell_event(self.id, "wbc_attacked", {
            "target_id": target.id,
            "target_type": target.cell_type.value,
            "damage": damage,
            "x": self.x, "y": self.y
        })

    def _transfer_energy(self, recipients):
        """Transfer energy to hungry cells"""
        capacity = 10 * self.get_gene_expression("capacity")
        for recipient in recipients[:1]:  # Transfer to one at a time
            if self.energy > capacity:
                transfer = capacity
                recipient.energy += transfer
                self.energy -= transfer

    def _consume_patches(self):
        """Consume from nearby patches"""
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 80)
        for patch in nearby_patches:
            consumed = patch.consume(self.consumption_rate)
            self.energy += consumed

    def _update_epigenetics_from_environment(self):
        """Update epigenetic state based on environmental factors"""
        # Count nearby cells (crowding)
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 100)
        crowding = len(nearby_cells) / 20.0  # Normalize

        # Check resources (abundance)
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 100)
        abundance = len(nearby_patches) / 5.0

        # Check stress (low energy, many threats)
        cancer_nearby = any(c.cell_type == CellType.CANCER for c in nearby_cells)
        stress = 1.0 if (self.energy < 30 or cancer_nearby) else 0.0

        # Update epigenetics
        signals = {
            "crowding": min(1.0, crowding),
            "abundance": min(1.0, abundance),
            "stress": stress,
        }
        self.epigenome.update_from_environment(signals, config)

        # Update traits after epigenetic change
        self._update_traits()

    # ========================================================================
    # NEURON BIOLOGY
    # ========================================================================

    def _neuron_biology(self) -> Optional['Cell']:
        """
        NEURON: Fires when inputs exceed threshold.
        Forms/strengthens connections with co-active neurons.
        Threshold influenced by genome.
        """
        # Sense environment
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 80)
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 120)

        # Integrate inputs
        self.membrane_potential *= 0.9

        # Input from patches (modulated by plasticity gene)
        plasticity = self.get_gene_expression("plasticity")
        for patch in nearby_patches:
            if patch.resource_type in ["knowledge", "synapse"]:
                self.membrane_potential += patch.concentration * 10 * plasticity
                patch.concentration *= 0.95

        # Input from connected neurons
        connected = [c for c in nearby_cells if c.id in self.synaptic_connections]
        for neuron in connected:
            if hasattr(neuron, 'last_fired') and neuron.last_fired == neuron.age:
                self.membrane_potential += 5

        # FIRE (threshold influenced by genome + epigenetics)
        if self.membrane_potential > self.firing_threshold:
            self._fire_action_potential()
            self.last_action = "fired"
            return None

        # Form connections (rate influenced by genome)
        synapse_rate = 0.05 * self.synapse_formation_rate
        for other in nearby_cells:
            if other.cell_type == CellType.NEURON and other.id != self.id:
                if random.random() < synapse_rate:
                    self.synaptic_connections.add(other.id)
                    self.last_action = "connected"
                    return None

        self.last_action = "waiting"
        return None

    def _fire_action_potential(self) -> None:
        """Fire action potential"""
        self.last_fired = self.age
        self.membrane_potential = -70.0
        self.energy -= 2
        # Notify Bion of neural firing event
        self.bion.notify_cell_event(self.id, "neuron_fired", {
            "x": self.x, "y": self.y,
            "membrane_potential": self.membrane_potential,
            "age": self.age
        })

    # ========================================================================
    # STEM CELL BIOLOGY
    # ========================================================================

    def _stem_biology(self) -> Optional['Cell']:
        """
        STEM: Multipurpose cells with multiple biological responses.

        Stem cells can:
        1. Sense cancer and differentiate into WBCs (immune response)
        2. Secrete factors that boost nearby WBC effectiveness
        3. Emergency differentiation when cancer dominates
        4. Phagocytose (engulf) small cancer clusters
        5. Self-renew and differentiate based on environmental signals
        """
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 120)
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 100)

        # Count cell types
        cell_counts = {}
        cancer_nearby = []
        wbc_nearby = []
        for c in nearby_cells:
            cell_counts[c.cell_type] = cell_counts.get(c.cell_type, 0) + 1
            if c.cell_type == CellType.CANCER:
                cancer_nearby.append(c)
            elif c.cell_type == CellType.WBC:
                wbc_nearby.append(c)

        total_cells = len(self.bion._all_cells)
        cancer_ratio = cell_counts.get(CellType.CANCER, 0) / max(total_cells, 1)

        # BEHAVIOR 1: Cancer sensing → differentiate into WBCs
        if len(cancer_nearby) >= 2:
            # Cancer detected! Spawn immune cells
            self.last_action = "detected_cancer"
            return self._differentiate(CellType.WBC)

        # BEHAVIOR 2: Emergency response when cancer dominates
        if cancer_ratio > 0.25:  # Cancer > 25% of population
            # All hands on deck - become WBC immediately
            self.last_action = "emergency_response"
            return self._differentiate(CellType.WBC)

        # BEHAVIOR 3: Phagocytosis - directly attack nearby cancer
        if cancer_nearby and self.energy > 70:
            target = cancer_nearby[0]
            damage = 20 * self.get_gene_expression("aggression")
            target.energy -= damage
            self.energy -= 15
            self.last_action = "phagocytosing_cancer"
            # Don't return yet, can still do other behaviors

        # BEHAVIOR 4: Immune boosting - strengthen nearby WBCs
        if wbc_nearby and self.energy > 60:
            boost = 1.2 * self.get_gene_expression("efficiency")
            for wbc in wbc_nearby:
                # Temporary boost to WBC attack power
                if not hasattr(wbc, '_attack_boost'):
                    wbc._attack_boost = 1.0
                wbc._attack_boost = min(wbc._attack_boost * boost, 2.0)
            self.energy -= 5
            self.last_action = "boosting_immune"

        # BEHAVIOR 5: Division rate influenced by environment
        division_rate = 0.1 * self.get_gene_expression("division_rate")

        # Divide more when cancer is high (emergency response)
        if cancer_ratio > 0.15:
            division_rate *= 2.0

        if self.energy > 120 and random.random() < division_rate:
            self.last_action = "divided"
            return self._divide()

        # BEHAVIOR 6: Differentiation based on patches
        for patch in nearby_patches:
            if patch.resource_type == "antibody" and cell_counts.get(CellType.WBC, 0) < 5:
                self.last_action = "became_wbc"
                return self._differentiate(CellType.WBC)
            elif patch.resource_type == "synapse" and cell_counts.get(CellType.NEURON, 0) < 8:
                self.last_action = "became_neuron"
                return self._differentiate(CellType.NEURON)
            elif patch.resource_type == "growth" and self.energy < 100:
                # Growth patches replenish stem cell energy
                consumed = patch.consume(20)
                self.energy += consumed

        self._wander()
        self.last_action = "monitoring"
        return None

    def _differentiate(self, new_type: CellType) -> 'Cell':
        """Differentiate into new cell type (epigenetic reset)"""
        # Create new genome for differentiated cell (same DNA, different expression)
        new_genome = copy.deepcopy(self.genome)
        new_genome.cell_type = new_type.value

        # Reset some epigenetic marks for differentiation
        new_epigenome = copy.deepcopy(self.epigenome)
        new_epigenome.reset()

        new_cell = Cell(f"{self.id}_diff", new_type, self.bion, self.x, self.y,
                       genome=new_genome, epigenome=new_epigenome)
        new_cell.energy = self.energy / 2
        self.energy /= 2
        self.differentiation_potential -= 0.3
        self.last_action = f"became_{new_type.value}"

        # Notify Bion of differentiation event
        self.bion.notify_cell_event(self.id, "stem_differentiated", {
            "new_type": new_type.value,
            "new_cell_id": new_cell.id,
            "x": self.x, "y": self.y
        })

        return new_cell

    def _divide(self) -> 'Cell':
        """Divide with genetic inheritance and mutation"""
        # Mutate genome
        child_genome = self.genome.mutate(config)

        # Inherit epigenetic marks
        child_epigenome = Epigenome()
        child_epigenome.inherit(self.epigenome, config)

        child = Cell(f"{self.id}_{self.age}", self.cell_type, self.bion,
                    self.x + random.uniform(-20, 20), self.y + random.uniform(-20, 20),
                    genome=child_genome, epigenome=child_epigenome)
        child.energy = self.energy / 2
        self.energy /= 2
        self.last_action = "divided"

        # Notify Bion of division event
        self.bion.notify_cell_event(self.id, "cell_divided", {
            "child_id": child.id,
            "cell_type": self.cell_type.value,
            "x": self.x, "y": self.y
        })

        return child

    # ========================================================================
    # WBC BIOLOGY
    # ========================================================================

    def _wbc_biology(self) -> None:
        """WBC: Detects and attacks cancer (range influenced by genome)"""
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, self.detection_radius)

        # Look for cancer
        cancer = [c for c in nearby_cells if c.cell_type == CellType.CANCER]

        if cancer:
            # Attack (power influenced by genome + epigenetics + stem cell boost)
            boost = getattr(self, '_attack_boost', 1.0)
            # Boost decays over time
            self._attack_boost = boost * 0.95

            target = cancer[0]
            damage = self.attack_power * self.get_gene_expression("attack_power") * boost
            target.energy -= damage
            self.energy -= 3
            self.last_action = "attacking_cancer"
        else:
            self._patrol()

        # Check for antibody patches
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 50)
        for patch in nearby_patches:
            if patch.resource_type == "antibody":
                self.energy += 5
                patch.concentration *= 0.8

        self.energy -= 1

    def _patrol(self) -> None:
        """Random patrol"""
        self._wander()
        self.last_action = "patrolling"

    # ========================================================================
    # RBC BIOLOGY
    # ========================================================================

    def _rbc_biology(self) -> None:
        """RBC: Transports resources between cells"""
        nearby_cells = self.bion.get_nearby_cells(self.x, self.y, 80)

        # Transfer energy to hungry cells (capacity influenced by genome)
        hungry = [c for c in nearby_cells if c.energy < 50 and c.id != self.id]
        capacity = 10 * self.get_gene_expression("capacity")
        if hungry and self.energy > 70:
            recipient = random.choice(hungry)
            transfer = capacity
            recipient.energy += transfer
            self.energy -= transfer
            self.last_action = "transferring"

        self._wander()
        self.energy -= 0.5

    # ========================================================================
    # CANCER BIOLOGY
    # ========================================================================

    def _cancer_biology(self) -> Optional['Cell']:
        """CANCER: Consumes resources, reproduces (rates influenced by genome)"""
        # Consume from patches
        nearby_patches = self.bion.get_nearby_patches(self.x, self.y, 80)
        for patch in nearby_patches:
            consumed = patch.consume(self.consumption_rate)
            self.energy += consumed

        # Reproduce (rate influenced by genome)
        repro_rate = 0.3 * self.get_gene_expression("reproduction_rate")
        if self.energy > 70 and random.random() < repro_rate:
            return self._divide_rapidly()

        self._move_toward_patches(nearby_patches)
        self.last_action = "consuming"
        self.energy -= 1

        return None

    def _divide_rapidly(self) -> 'Cell':
        """Rapid division with mutation"""
        child_genome = self.genome.mutate(config)
        child_epigenome = Epigenome()
        child_epigenome.inherit(self.epigenome, config)

        child = Cell(f"{self.id}_c_{random.randint(100,999)}", CellType.CANCER,
                    self.bion, self.x, self.y,
                    genome=child_genome, epigenome=child_epigenome)
        child.energy = self.energy / 2
        self.energy /= 2
        self.last_action = "divided"
        return child

    def _move_toward_patches(self, patches):
        """Move toward resource patches"""
        if patches:
            patch = patches[0]
            self._move_toward(patch.x, patch.y)
        else:
            self._wander()

    # ========================================================================
    # SHARED
    # ========================================================================

    def _move_toward(self, target_x: float, target_y: float) -> None:
        """Move toward target (speed influenced by genome)"""
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.sqrt(dx*dx + dy*dy)

        if distance > 0:
            speed = 10.0 * self.movement_speed
            move_x = (dx / distance) * min(speed, distance)
            move_y = (dy / distance) * min(speed, distance)
            self.x = max(0, min(self.bion.width, self.x + move_x))
            self.y = max(0, min(self.bion.height, self.y + move_y))
            self.bion.cell_positions[self.id] = (self.x, self.y)
            self.energy -= 1

    def _wander(self) -> None:
        """Random wandering"""
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(10, 30) * self.movement_speed
        self.x += math.cos(angle) * distance
        self.y += math.sin(angle) * distance
        self.x = max(0, min(self.bion.width, self.x))
        self.y = max(0, min(self.bion.height, self.y))
        self.bion.cell_positions[self.id] = (self.x, self.y)

    def die(self) -> None:
        """Cell death"""
        self.alive = False

        # Notify Bion of death event (before unregistering)
        self.bion.notify_cell_event(self.id, "cell_died", {
            "cell_type": self.cell_type.value,
            "age": self.age,
            "cause": "energy" if self.energy <= 0 else "age",
            "x": self.x, "y": self.y
        })

        self.bion.unregister_cell(self.id)