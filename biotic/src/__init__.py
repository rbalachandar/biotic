"""
Biotic - AI as Bion (Living Organism)

A biological emergence system where:
- AI = Bion (from Greek βίον = living organism): The organism that hosts cells
- Cells = Autonomous: Follow ONLY biological rules (no tasks)
- Genome + Epigenetics: Cells have DNA and environmentally-modulated gene expression
- Co-evolution: Cells affect Bion → Bion responds → Cells adapt
"""

from .config import Config
from .genome import Genome, Gene, Chromosome, GeneType, random_genome, create_genome_from_dna
from .epigenetics import Epigenome, random_epigenome
from .cell import Cell, CellType
from .bion import Bion, ResourcePatch
from .llm_client import LLMClient, LLMMessage, LLMResponse, create_llm_client

__version__ = "1.0.0"
__author__ = "Biotic Team"

__all__ = [
    # Config
    "Config",
    # Genome
    "Genome", "Gene", "Chromosome", "GeneType", "random_genome", "create_genome_from_dna",
    # Epigenetics
    "Epigenome", "random_epigenome",
    # Cell
    "Cell", "CellType",
    # Bion
    "Bion", "ResourcePatch",
    # LLM
    "LLMClient", "LLMMessage", "LLMResponse", "create_llm_client",
]
