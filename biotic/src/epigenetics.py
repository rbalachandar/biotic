"""
Epigenetics system - Environment influences gene expression
"""

import random
from typing import Dict, Set, Optional
from dataclasses import dataclass, field


@dataclass
class Epigenome:
    """Chemical modifications to DNA that regulate gene expression"""

    # Methylation levels (0-1) for each gene
    # Higher methylation = lower gene expression
    methylation: Dict[str, float] = field(default_factory=dict)

    # Histone modifications (affect chromatin structure)
    histone_modifications: Dict[str, float] = field(default_factory=dict)

    # Environmental memory
    environmental_memory: Dict[str, float] = field(default_factory=lambda: {
        "stress": 0.0,
        "abundance": 0.0,
        "crowding": 0.0,
    })

    def __post_init__(self):
        # Initialize some default methylation if empty
        if not self.methylation:
            self.methylation = {
                "efficiency": 0.0,
                "storage": 0.0,
                "exploration": 0.0,
                "aggression": 0.0,
                "size": 0.0,
                "speed": 0.0,
            }

    def get_methylation(self, gene_name: str) -> float:
        """Get methylation level for a specific gene"""
        return self.methylation.get(gene_name, 0.0)

    def set_methylation(self, gene_name: str, level: float) -> None:
        """Set methylation level for a specific gene"""
        self.methylation[gene_name] = max(0.0, min(1.0, level))

    def update_from_environment(self, signals: Dict[str, float], config) -> None:
        """
        Update epigenetic state based on environmental signals
        This is how environment influences gene expression without changing DNA
        """
        # Get epigenetics config
        epi_config = config.epigenetics if hasattr(config, 'epigenetics') else config

        # Stress increases methylation (silences genes)
        stress = signals.get("stress", 0.0)
        if stress > 0.5:
            for gene in self.methylation:
                # Methylate genes to suppress activity during stress
                rate = epi_config.methylation_rate if hasattr(epi_config, 'methylation_rate') else 0.05
                self.methylation[gene] = min(1.0, self.methylation[gene] + rate * stress)

        # Abundance decreases methylation (allows expression)
        abundance = signals.get("abundance", 0.0)
        if abundance > 0.7:
            for gene in self.methylation:
                # Demethylate to allow more activity
                rate = epi_config.demethylation_rate if hasattr(epi_config, 'demethylation_rate') else 0.02
                self.methylation[gene] = max(0.0, self.methylation[gene] - rate * abundance)

        # Crowding affects social genes
        crowding = signals.get("crowding", 0.0)
        if crowding > 0.6:
            # Increase aggression, decrease exploration
            if "aggression" in self.methylation:
                self.methylation["aggression"] = max(0.0, self.methylation["aggression"] - 0.1)
            if "exploration" in self.methylation:
                self.methylation["exploration"] = min(1.0, self.methylation["exploration"] + 0.1)

        # Update environmental memory
        for signal, value in signals.items():
            if signal in self.environmental_memory:
                # Slowly adapt to environment
                old = self.environmental_memory[signal]
                self.environmental_memory[signal] = old * 0.9 + value * 0.1
            else:
                self.environmental_memory[signal] = value

    def inherit(self, parent: 'Epigenome', config: 'Config') -> None:
        """
        Inherit epigenetic marks with some reset
        Some epigenetic marks are passed to offspring
        """
        # Get epigenetics config
        epi_config = config.epigenetics if hasattr(config, 'epigenetics') else config
        inheritance_rate = epi_config.epigenetic_inheritance if hasattr(epi_config, 'epigenetic_inheritance') else 0.5

        # Inherit methylation patterns with reset
        for gene, parent_level in parent.methylation.items():
            # Epigenetic inheritance - partial transmission
            if random.random() < inheritance_rate:
                self.methylation[gene] = parent_level * 0.5
            else:
                # Reset to baseline
                self.methylation[gene] = parent_level * 0.2

        # Inherit histone modifications more strongly
        for mod, level in parent.histone_modifications.items():
            self.histone_modifications[mod] = level * 0.8

        # Start with fresh environmental memory
        self.environmental_memory = {}

    def express_gene(self, gene: 'Gene', genome: 'Genome') -> float:
        """
        Calculate actual expression level of a gene
        Considers base expression + epigenetic state + environmental memory
        """
        base_expression = gene.expression_level
        methylation = self.get_methylation(gene.name)

        # Methylation reduces expression
        epigenetic_factor = 1.0 - methylation

        # Environmental effects
        environmental_factor = 1.0

        # Stress suppresses most genes except stress-response
        if self.environmental_memory.get("stress", 0.0) > 0.7:
            if "stress" not in gene.name.lower():
                environmental_factor *= 0.5

        # Abundance enhances growth genes
        if self.environmental_memory.get("abundance", 0.0) > 0.7:
            if "efficiency" in gene.name or "storage" in gene.name:
                environmental_factor *= 1.2

        return base_expression * epigenetic_factor * environmental_factor

    def reset(self) -> None:
        """Reset all epigenetic marks (for stem cells or experimental conditions)"""
        self.methylation = {k: 0.0 for k in self.methylation}
        self.histone_modifications = {}
        self.environmental_memory = {}

    def __str__(self) -> str:
        """String representation"""
        methylated_count = sum(1 for v in self.methylation.values() if v > 0.1)
        return f"Epigenome({methylated_count}/{len(self.methylation)} genes methylated)"


def random_epigenome() -> Epigenome:
    """Generate a random epigenome"""
    return Epigenome()
