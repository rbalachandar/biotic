"""
Configuration system for BioCell simulation
"""

import yaml
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class SimulationConfig:
    """Core simulation parameters"""
    ticks_per_generation: int = 100
    max_generations: int = 1000
    seed: int = 42
    time_step: float = 0.1


@dataclass
class EnvironmentConfig:
    """World parameters"""
    width: float = 200.0
    height: float = 200.0
    spatial_resolution: float = 1.0
    boundary_type: str = "reflective"  # reflective, periodic, open


@dataclass
class ResourceConfig:
    """Resource parameters"""
    data_initial: float = 10000
    data_regeneration: float = 0.05
    data_patch_size: float = 20.0
    data_distribution: str = "clustered"

    compute_initial: float = 5000
    compute_regeneration: float = 0.08
    compute_patch_size: float = 15.0
    compute_distribution: str = "random"

    nutrients_initial: float = 8000
    nutrients_regeneration: float = 0.10
    nutrients_patch_size: float = 25.0
    nutrients_distribution: str = "uniform"


@dataclass
class CellConfig:
    """Cell parameters"""
    initial_population: int = 20
    max_population: int = 100
    basal_metabolic_rate: float = 0.5
    reproduction_cost: float = 50.0
    reproduction_energy_transfer: float = 30.0
    initial_energy: float = 150.0


@dataclass
class MutationConfig:
    """Genetic parameters"""
    point_mutation_rate: float = 0.01
    gene_duplication_rate: float = 0.001
    gene_deletion_rate: float = 0.0005
    chromosomal_rearrangement_rate: float = 0.0001
    beneficial_mutation_bias: float = 0.3
    mutation_strength: float = 0.1


@dataclass
class LearningConfig:
    """
    Learning parameters (EXPERIMENTAL - NOT YET IMPLEMENTED)

    This configuration is reserved for future neural network-based learning features.
    Currently not used in the simulation.
    """
    enabled: bool = False  # Disabled until implemented
    learning_rate: float = 0.1
    memory_capacity: int = 10
    experience_decay: float = 0.05
    neural_hidden_size: int = 8


@dataclass
class EpigeneticsConfig:
    """Epigenetic parameters"""
    enabled: bool = True
    methylation_rate: float = 0.05
    demethylation_rate: float = 0.02
    epigenetic_inheritance: float = 0.5
    environmental_sensitivity: float = 0.5


@dataclass
class DifferentiationConfig:
    """Differentiation parameters"""
    potency_levels: int = 5
    differentiation_threshold: float = 0.7
    environmental_sensitivity: float = 0.5
    maturation_age: int = 50


@dataclass
class MultiCellularConfig:
    """
    Multi-cellularity parameters (EXPERIMENTAL - NOT YET IMPLEMENTED)

    This configuration is reserved for future multi-cellular organism features.
    Currently not used in the simulation.
    """
    enabled: bool = False  # Disabled until implemented
    adhesion_strength: float = 0.5
    max_organism_size: int = 50
    signaling_range: float = 10.0
    differentiation_trigger: float = 0.8


@dataclass
class SignalingConfig:
    """
    Cell-cell communication parameters (EXPERIMENTAL - NOT YET IMPLEMENTED)

    This configuration is reserved for future cell signaling features.
    Currently not used in the simulation.
    """
    enabled: bool = False  # Disabled until implemented
    signal_decay: float = 0.1
    detection_threshold: float = 0.3
    max_signal_strength: float = 1.0


@dataclass
class SpeciesConfig:
    """
    Multi-species parameters (EXPERIMENTAL - NOT YET IMPLEMENTED)

    This configuration is reserved for future multi-species simulation features.
    Currently not used in the simulation.
    """
    enabled: bool = False  # Disabled until implemented
    num_species: int = 3
    competition_matrix: Dict[str, Dict[str, float]] = field(default_factory=dict)
    predator_prey_ratio: float = 0.3


class Config:
    """Main configuration container"""

    def __init__(self, config_path: Optional[str] = None):
        self.simulation = SimulationConfig()
        self.environment = EnvironmentConfig()
        self.resources = ResourceConfig()
        self.cells = CellConfig()
        self.mutation = MutationConfig()
        self.learning = LearningConfig()
        self.epigenetics = EpigeneticsConfig()
        self.differentiation = DifferentiationConfig()
        self.multi_cellular = MultiCellularConfig()
        self.signaling = SignalingConfig()
        self.species = SpeciesConfig()

        if config_path:
            self.load_from_yaml(config_path)

    def load_from_yaml(self, path: str) -> None:
        """Load configuration from YAML file"""
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(config_path) as f:
            data = yaml.safe_load(f)

        # Apply loaded config
        for section, values in data.items():
            if hasattr(self, section):
                section_obj = getattr(self, section)
                for key, value in values.items():
                    if hasattr(section_obj, key):
                        setattr(section_obj, key, value)

    def save_to_yaml(self, path: str) -> None:
        """Save configuration to YAML file"""
        config_dict = {
            "simulation": self.simulation.__dict__,
            "environment": self.environment.__dict__,
            "resources": self.resources.__dict__,
            "cells": self.cells.__dict__,
            "mutation": self.mutation.__dict__,
            "learning": self.learning.__dict__,
            "epigenetics": self.epigenetics.__dict__,
            "differentiation": self.differentiation.__dict__,
            "multi_cellular": self.multi_cellular.__dict__,
            "signaling": self.signaling.__dict__,
            "species": self.species.__dict__,
        }

        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False)

    def validate(self) -> bool:
        """Validate configuration parameters"""
        errors = []

        # Check ranges
        if self.mutation.point_mutation_rate < 0 or self.mutation.point_mutation_rate > 1:
            errors.append("mutation.point_mutation_rate must be between 0 and 1")

        if self.cells.initial_population < 1:
            errors.append("cells.initial_population must be at least 1")

        if self.cells.max_population < self.cells.initial_population:
            errors.append("cells.max_population must be >= cells.initial_population")

        # Check learning dependencies
        if self.learning.enabled and not hasattr(self, '_numpy_available'):
            try:
                import numpy as np
                self._numpy_available = True
            except ImportError:
                errors.append("learning.enabled=True requires numpy package")
                self.learning.enabled = False

        if errors:
            for error in errors:
                print(f"Config Error: {error}")
            return False

        return True

    def __str__(self) -> str:
        """String representation"""
        return f"Config(sim_ticks={self.simulation.ticks_per_generation}, " \
               f"pop_max={self.cells.max_population}, " \
               f"mutation_rate={self.mutation.point_mutation_rate})"


# Default configuration instance
default_config = Config()
