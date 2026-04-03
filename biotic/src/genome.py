"""
Genome system with proper gene structure and realistic mutations
"""

import random
import copy
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from enum import Enum


class GeneType(Enum):
    """Types of genes"""
    METABOLIC = "metabolic"
    BEHAVIORAL = "behavioral"
    STRUCTURAL = "structural"


@dataclass
class Gene:
    """A single gene with specific function"""
    name: str
    gene_type: GeneType
    expression_level: float = 1.0  # How strongly this gene is expressed
    epigenetic_state: float = 0.0  # Methylation level (0-1)
    sequence: str = ""  # DNA sequence (auto-generated if empty)

    def __post_init__(self):
        if not self.sequence:
            self.sequence = self._generate_sequence()

    def _generate_sequence(self) -> str:
        """Generate random DNA sequence"""
        length = random.randint(10, 30)
        return ''.join(random.choice('ACGT') for _ in range(length))

    def express(self, epigenome: 'Epigenome') -> float:
        """Get expression level considering epigenetics"""
        methylation = epigenome.get_methylation(self.name)
        return self.expression_level * (1.0 - methylation)

    def mutate(self, rate: float, config: 'Config') -> 'Gene':
        """Apply mutation to gene"""
        new_gene = copy.deepcopy(self)

        # Point mutation - change sequence
        if random.random() < rate:
            seq_list = list(new_gene.sequence)
            pos = random.randint(0, len(seq_list) - 1)
            seq_list[pos] = random.choice('ACGT')
            new_gene.sequence = ''.join(seq_list)

        # Expression level mutation
        if random.random() < rate * 0.5:
            change = random.gauss(0, rate * 0.5)
            new_gene.expression_level = max(0.1, min(2.0, new_gene.expression_level + change))

        return new_gene


class Chromosome:
    """A chromosome containing multiple genes"""

    def __init__(self, name: str, genes: Optional[List[Gene]] = None):
        self.name = name
        self.genes: Dict[str, Gene] = {}

        if genes:
            for gene in genes:
                self.genes[gene.name] = gene
        else:
            self._generate_default_genes()

    def _generate_default_genes(self):
        """Generate default set of genes"""
        # Metabolic genes
        self.add_gene(Gene("efficiency", GeneType.METABOLIC, expression_level=0.7))
        self.add_gene(Gene("storage", GeneType.METABOLIC, expression_level=0.8))

        # Behavioral genes
        self.add_gene(Gene("exploration", GeneType.BEHAVIORAL, expression_level=0.5))
        self.add_gene(Gene("aggression", GeneType.BEHAVIORAL, expression_level=0.3))

        # Structural genes
        self.add_gene(Gene("size", GeneType.STRUCTURAL, expression_level=1.0))
        self.add_gene(Gene("speed", GeneType.STRUCTURAL, expression_level=1.0))

    def add_gene(self, gene: Gene) -> None:
        """Add a gene to this chromosome"""
        self.genes[gene.name] = gene

    def remove_gene(self, gene_name: str) -> None:
        """Remove a gene from this chromosome"""
        if gene_name in self.genes and len(self.genes) > 1:
            del self.genes[gene_name]

    def duplicate_gene(self, gene_name: str) -> None:
        """Duplicate a gene (creates copy for evolution)"""
        if gene_name in self.genes:
            original = self.genes[gene_name]
            new_gene = Gene(
                f"{gene_name}_copy",
                original.gene_type,
                original.sequence,
                original.expression_level * 0.8  # Duplicates often weaker initially
            )
            self.add_gene(new_gene)

    def get_genes_by_type(self, gene_type: GeneType) -> List[Gene]:
        """Get all genes of a specific type"""
        return [g for g in self.genes.values() if g.gene_type == gene_type]

    def recombine(self, other: 'Chromosome') -> 'Chromosome':
        """Meiotic recombination - mix with another chromosome"""
        child_genes = {}
        all_genes = set(self.genes.keys()) | set(other.genes.keys())

        for gene_name in all_genes:
            if gene_name in self.genes and gene_name in other.genes:
                # Both have it - choose one
                source = self if random.random() < 0.5 else other
                child_genes[gene_name] = copy.deepcopy(source.genes[gene_name])
            elif gene_name in self.genes:
                child_genes[gene_name] = copy.deepcopy(self.genes[gene_name])
            else:
                child_genes[gene_name] = copy.deepcopy(other.genes[gene_name])

        return Chromosome(f"{self.name}_recombined", list(child_genes.values()))


class Genome:
    """Complete genome with multiple chromosomes"""

    def __init__(self, chromosomes: Optional[List[Chromosome]] = None):
        self.chromosomes: Dict[str, Chromosome] = {}
        self.cell_type: Optional[str] = None  # Type of differentiated cell

        if chromosomes:
            for chrom in chromosomes:
                self.chromosomes[chrom.name] = chrom
        else:
            self._generate_default_genome()

    def _generate_default_genome(self):
        """Generate default genome structure"""
        # Autosome - main body of genetic information
        self.add_chromosome(Chromosome("autosome"))
        # Sex chromosome - determines reproduction characteristics
        self.add_chromosome(Chromosome("sex"))

    def add_chromosome(self, chromosome: Chromosome) -> None:
        """Add a chromosome to the genome"""
        self.chromosomes[chromosome.name] = chromosome

    def get_all_genes(self) -> List[Gene]:
        """Get all genes from all chromosomes"""
        genes = []
        for chrom in self.chromosomes.values():
            genes.extend(chrom.genes.values())
        return genes

    def mutate(self, config: 'Config') -> 'Genome':
        """Apply mutations respecting biological constraints"""
        new_genome = copy.deepcopy(self)
        mutation_config = config.mutation

        # Track if any mutation occurred
        mutated = False

        # Point mutations - low rate per gene
        point_mutation_count = 0
        for chrom in new_genome.chromosomes.values():
            for gene in chrom.genes.values():
                if random.random() < mutation_config.point_mutation_rate:
                    chrom.genes[gene.name] = gene.mutate(
                        mutation_config.mutation_strength, config
                    )
                    point_mutation_count += 1
                    mutated = True

        # Gene duplication - rare, often beneficial
        if random.random() < mutation_config.gene_duplication_rate:
            chrom = random.choice(list(new_genome.chromosomes.values()))
            if chrom.genes:
                gene_to_duplicate = random.choice(list(chrom.genes.keys()))
                chrom.duplicate_gene(gene_to_duplicate)
                mutated = True

        # Gene deletion - rare, often harmful
        if random.random() < mutation_config.gene_deletion_rate:
            chrom = random.choice(list(new_genome.chromosomes.values()))
            if len(chrom.genes) > 3:  # Keep minimum genes
                gene_to_delete = random.choice(list(chrom.genes.keys()))
                chrom.remove_gene(gene_to_delete)
                mutated = True

        # Beneficial mutation bias - occasionally make positive changes
        if mutated and random.random() < mutation_config.beneficial_mutation_bias:
            # Strengthen a random beneficial trait
            chrom = random.choice(list(new_genome.chromosomes.values()))
            if chrom.genes:
                gene = random.choice(list(chrom.genes.values()))
                # Increase expression of functional genes
                if gene.gene_type in [GeneType.METABOLIC, GeneType.STRUCTURAL]:
                    gene.expression_level = min(2.0, gene.expression_level * 1.1)
                mutated = True

        return new_genome

    def recombine(self, other: 'Genome') -> 'Genome':
        """Sexual recombination - mix genomes"""
        child_chromosomes = {}

        for chrom_name in self.chromosomes:
            if chrom_name in other.chromosomes:
                # Recombine chromosomes
                child_chromosomes[chrom_name] = self.chromosomes[chrom_name].recombine(
                    other.chromosomes[chrom_name]
                )
            else:
                # Only in self
                child_chromosomes[chrom_name] = copy.deepcopy(self.chromosomes[chrom_name])

        return Genome(list(child_chromosomes.values()))

    def get_trait_value(self, trait_name: str) -> float:
        """Get the value of a trait based on gene expression"""
        # Find gene that controls this trait
        for chrom in self.chromosomes.values():
            if trait_name in chrom.genes:
                gene = chrom.genes[trait_name]
                return gene.expression_level

        # Default value if gene not found
        defaults = {
            "efficiency": 0.7,
            "storage": 0.8,
            "exploration": 0.5,
            "aggression": 0.3,
            "size": 1.0,
            "speed": 1.0,
        }
        return defaults.get(trait_name, 0.5)

    def distance(self, other: 'Genome') -> float:
        """Calculate genetic distance between two genomes"""
        distance = 0.0

        # Compare chromosome structure
        my_chroms = set(self.chromosomes.keys())
        other_chroms = set(other.chromosomes.keys())
        distance += len(my_chroms.symmetric_difference(other_chroms)) * 5.0

        # Compare gene content
        my_genes = {g.name for chrom in self.chromosomes.values() for g in chrom.genes.values()}
        other_genes = {g.name for chrom in other.chromosomes.values() for g in chrom.genes.values()}
        distance += len(my_genes.symmetric_difference(other_genes)) * 2.0

        # Compare expression levels
        common_genes = my_genes & other_genes
        for gene_name in common_genes:
            my_val = self.get_trait_value(gene_name)
            other_val = other.get_trait_value(gene_name)
            distance += abs(my_val - other_val)

        return distance


def random_genome() -> Genome:
    """Generate a random genome"""
    return Genome()


def create_genome_from_dna(dna_dict: Dict[str, Any]) -> Genome:
    """
    Create genome from DNA dict format.

    Args:
        dna_dict: Dictionary with 'genes' key containing gene data

    Returns:
        Genome with specified genes

    Example:
        >>> dna = {
        ...     "genes": [
        ...         {"name": "efficiency", "type": "metabolic", "expression": 0.8},
        ...         {"name": "speed", "type": "structural", "expression": 1.0}
        ...     ]
        ... }
        >>> genome = create_genome_from_dna(dna)
    """
    genome = Genome()

    if "genes" in dna_dict:
        chrom = Chromosome("custom", [])
        for gene_data in dna_dict["genes"]:
            gene_type = GeneType.METABOLIC
            if gene_data.get("type") == "behavioral":
                gene_type = GeneType.BEHAVIORAL
            elif gene_data.get("type") == "structural":
                gene_type = GeneType.STRUCTURAL

            chrom.add_gene(Gene(
                gene_data["name"],
                gene_type,
                expression_level=gene_data.get("expression", 1.0)
            ))
        genome.add_chromosome(chrom)

    return genome
