# Biotic - AI as Bion (Living Organism)

**Biological emergence with AI using Multi-Agent Cellular Architecture**

Biotic explores true emergence where:
- **Bion** (from Greek βίον = living organism): The organism that hosts cells
- **Cells = Autonomous Multi-Agent Systems**: Each cell contains 5 organelles (sub-agents) that vote on actions
- **Genome + Epigenetics**: Cells have DNA and environmentally-modulated gene expression
- **Co-evolution**: Cells affect Bion → Bion responds → Cells adapt (evolution over generations)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set API key
echo "ZHIPU_API_KEY=your_key" > .env

# Optional: Adjust rate limiting for GLM API (default: 3 seconds between calls)
# Use if you hit 429 rate limit errors
echo "GLM_RATE_LIMIT_DELAY=5.0" >> .env  # 5 seconds between API calls

# Run demo
python biotic/experiments/demo.py

# Run web visualization (interactive browser-based)
python biotic/experiments/visualize_web.py

# Run ASCII visualization (terminal-based, works anywhere)
python biotic/experiments/visualize_ascii.py
```

## The Architecture

<img src="./docs/concept.png">

<img src="./docs/biotic-lifecycle.png">

```
┌─────────────────────────────────────────────────────────────────┐
│                    CYCLE (Every 10 ticks)                       │
└─────────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┴────────────────────┐
         │                                         │
         ▼                                         ▼
┌─────────────────┐                     ┌───────────────────┐
│   CELLS LIVE    │                     │   BION SUMMARIZES │
│  (Autonomous)   │────────────────────→│   ACTIVITY        │
│                 │  Cell positions,    │                   │
│ • Neuron fires  │  energy, actions    │ • Population      │
│ • Stem divides  │                     │ • Neural activity │
│ • WBC attacks   │                     │ • Cancer threat   │
│ • Cancer grows  │                     │ • Resources       │
└─────────────────┘                     └───────────────────┘
                                                   │
                                                   ▼
                                       ┌──────────────────────┐
                                       │   SEND TO AI         │
                                       │   (as Bion)          │
                                       └──────────────────────┘
                                                   │
                                                   │  
                                                   ▼  
                                       ┌─────────────────────┐
                                       │   AI (BION)         │       
                                       │   Reads summary     │
                                       │   Generates:        │
                                       │   • New patches     │
                                       │   • Bion response   │
                                       │   • Environmental   │
                                       │     changes         │
                                       └─────────────────────┘
                                                   │
                                                   ▼
                                       ┌─────────────────────┐
                                       │   BION UPDATES      │
                                       │   • Creates patches │
                                       │   • Environment     │
                                       │   • Changes state   │
                                       └─────────────────────┘
                                                   │
                                                   ▼
                                       ┌──────────────────────┐
                                       │   CELLS SENSE        │
                                       │   NEW ENVIRONMENT    │
                                       │   • Move to patches  │
                                       │   • Consume resources│
                                       │   • Update           │
                                       │     epigenetics      │
                                       └──────────────────────┘
```

## Key Point: AI NEVER Directs Cells

**What AI does NOT do:**
- ❌ Tell cells what to do
- ❌ Give tasks to cells
- ❌ Control cell behavior

**What AI (Bion) DOES do:**
- ✅ Observes cell activity (summary)
- ✅ Generates environment/resources (patches)
- ✅ Responds to patterns (bion state)

**What CELLS do:**
- ✅ Contain 5 organelles (sub-agents) that negotiate actions
- ✅ Follow ONLY biological rules
- ✅ Sense environment (patches from AI)
- ✅ Respond autonomously via organelle voting
- ✅ Genome determines traits, epigenetics modulates expression

## 🧬 The Organelle System: Multi-Agent Cellular Architecture

Each cell is NOT a single agent - it's a **multi-agent system** where 5 organelles vote on actions:

| Organelle | Role | Weight | Biological Function |
|-----------|------|--------|---------------------|
| **Nucleus** | "Brain" - Genetic identity | 2.0 | Manages cell type goals, long-term biological imperatives |
| **Mitochondria** | Energy manager | 3.0 (can VETO) | Monitors ATP, can veto energy-expensive actions |
| **Membrane** | Sensory organ | 1.0 | Detects signals, chemotaxis, crowding |
| **Ribosomes** | Maintenance crew | 0.5 | Handles wear and tear, age-related repair |
| **Endoplasmic Reticulum** | Quality control | 1.0 | Monitors gene expression, stress responses |

### How It Works:

```
Cell faces environment
        ↓
Each organelle perceives & proposes action
        ↓
WEIGHTED VOTING (Nucleus=2×, Mitochondria=3× veto power, etc.)
        ↓
Cell executes winning action
```

**Example:**
```
STEM CELL encounters cancer:
├─ Nucleus: "Differentiate into WBC!" (priority: 0.8)
├─ Mitochondria: "Energy OK, no veto" ✓
├─ Membrane: "Cancer detected nearby"
├─ Ribosomes: "No maintenance needed"
└─ ER: "Gene expression normal"

WINNING VOTE: Differentiate → Cell becomes WBC
```

This is **biological democracy**, not a single "agent" controlling the cell!

## System Execution Flow

<img src="./docs/bion_evolution_scenarios.png">

Neither cells nor AI "know" the outcome. Intelligence emerges from their interaction!

## Genome + Epigenetics in Biotic

**Each cell has:**
- **Genome**: DNA with genes (firing_threshold, aggression, reproduction_rate, etc.)
- **Epigenome**: Chemical modifications that modulate gene expression

**Environment affects epigenetics:**
- Crowding → ↑ aggression genes expressed
- Abundance → ↓ methylation (more expression)
- Stress → ↑ methylation (suppress non-essential)

**Inheritance:**
- Offspring get mutated genome
- Epigenetic marks partially inherited
- Traits recalculated each generation

This adds another layer to co-evolution: the environment affects not just which cells survive, but how their genes are expressed!

## Project Structure

```
biotic/
├── biotic/                        # Main system
│   ├── src/
│   │   ├── cell.py               # Biological cells with organelle system
│   │   ├── genome.py             # Genetic encoding (genes, chromosomes)
│   │   ├── epigenetics.py        # Epigenetic regulation (environment → gene expression)
│   │   ├── organelle.py          # Multi-agent organelle system (Nucleus, Mitochondria, etc.)
│   │   ├── bion.py               # Bion (AI-powered living organism)
│   │   ├── config.py             # Configuration classes
│   │   └── llm_client.py         # Multi-provider AI client (GLM, OpenAI, etc.)
│   ├── experiments/
│   │   ├── demo.py               # Main demo
│   │   ├── visualize_web.py      # Interactive web-based visualization
│   │   └── visualize_ascii.py   # Terminal-based visualization (works anywhere)
│   └── README.md
├── docs/                          # Documentation
│   ├── BION_CELL_INTERACTION.md   # How AI interacts with cells
│   └── REVIEW_AND_CLEANUP.md     # Self-critique
├── frames/                       # Generated visualization frames (if using save mode)
└── requirements.txt
```

## Genome & Epigenetics

Each cell has:
- **Genome**: DNA with genes determining traits (threshold, speed, aggression, etc.)
- **Epigenome**: Chemical modifications that modulate gene expression based on environment

### Genes by Cell Type

| Cell Type | Genes | Effect | Behaviors |
|-----------|-------|--------|----------|
| **Neuron** | firing_threshold, synapse_formation, plasticity | When to fire, how to connect | Fires when threshold reached, forms connections with co-active neurons |
| **WBC** | attack_power, detection_radius, aggression | Combat effectiveness | Detects and attacks cancer, boosted by nearby stem cells |
| **RBC** | capacity, efficiency | Resource transport | Transfers energy to hungry cells |
| **Cancer** | reproduction_rate, consumption_rate, evasion | Growth and survival | Consumes resources, reproduces rapidly |
| **Stem** | differentiation_potential, division_rate, sensing, aggression | Adaptability | **6 Biological Responses:** 1) Senses nearby cancer → differentiates into WBCs, 2) Emergency mode when cancer >25% population, 3) Phagocytoses (engulfs and attacks) nearby cancer, 4) Boosts nearby WBC attack power by 20%, 5) Self-renews, 6) Differentiates based on AI patches |

### Epigenetic Regulation

Environment affects gene expression without changing DNA:
- **Crowding** → ↑ aggression, ↓ exploration genes methylated
- **Abundance** (many patches) → ↓ methylation (more gene expression)
- **Stress** (threats, low energy) → ↑ methylation (suppress non-essential genes)

### Inheritance

When cells divide:
1. **Genome**: Copied with mutations (point mutations, gene duplication/deletion)
2. **Epigenome**: Partially inherited (50% transmission, marks reset to 20%)
3. **Traits**: Recalculated based on new genome + epigenome state

## Visualization

Biotic offers multiple visualization options:

### 1. Web Visualization (Interactive Browser-based)

![Biotic Simulation Demo](./docs/biotic.gif)

**Interactive web-based visualization with real-time controls:**
```bash
python biotic/experiments/visualize_web.py
```

**Features:**
- 🎮 **Interactive controls**: Start, Pause, Step, Restart buttons
- 📊 **Live stats panel**: Generation count, population by type, environment health
- 🔍 **Bion awareness**: Shows cells known, neural networks detected, recent events
- 🎨 **Distinct cell shapes**: ★ Neurons, ● Stem, ■ WBCs, ◎ RBCs, ✕ Cancer
- ⚡ **Attack visualization**: Red lightning bolts show WBCs attacking cancer
- 🔗 **Neural connections**: Blue lines between connected neurons
- 🌐 **Environment dashboard**: State, resources, energy levels
- ⏸️ **Configurable speed**: Adjust simulation speed with slider
- 🔄 **Auto-restart**: Start fresh simulation without page refresh

**Cell Indicators:**
- Cyan ring around cell = Consuming AI patches
- Gold glow = Notable cell (Bion has noticed it)
- Legend bar below canvas shows all cell types

### 2. ASCII Visualization (Terminal-based)
```bash
python biotic/experiments/visualize_ascii.py
```
**Features:**
- ✅ Works in any terminal (no GUI required)
- ✅ Shows density numbers (2-9) for clustered cells
- ✅ Color-coded cell types when supported
- ✅ Real-time stats panel
- ✅ Configurable mutation rates and generations

**Symbols:**
- `@` = Neurons, `S` = Stem cells, `W` = WBCs, `R` = RBCs, `X` = Cancer
- Numbers 2-9 = Multiple cells clustered at same position

## Configuration

### Rate Limiting
The LLM client includes rate limiting for API calls:
- Default: 3 seconds between GLM calls
- Exponential backoff for 429 errors (5s → 10s → 20s)
- Configurable via `GLM_RATE_LIMIT_DELAY` environment variable

### Demo Mode
Visualizations use **DEMO_MODE** by default:
- No API calls required
- Mock LLM generates realistic patch responses
- Works offline without rate limiting

### Simulation Parameters
In `visualize_ascii.py`:
- `GENERATIONS`: 200 (default simulation length)
- `MUTATION_RATE_MULTIPLIER`: 3.0× (higher = faster evolution)
- `MAX_POPULATION`: 60 (carrying capacity)

## What Emerges

From simple biological rules + organelle voting + genome/epigenetics, complex behaviors emerge:

- **Neural networks**: Spontaneously form via organelle-coordinated firing and synapse formation
- **Multi-agent cellular behavior**: Each cell's 5 organelles negotiate actions (biological democracy)
- **Immune response**: WBCs hunt cancer, stem cells provide support via immune boosting
- **Resource distribution**: RBCs transfer energy to hungry cells (capacity genome-influenced)
- **Evolutionary arms race**: Cancer evolves → Bion responds → Stem cells adapt → WBCs coordinate
- **Emergent intelligence**: No single "agent" controls cells; intelligence arises from organelle collaboration

## Requirements

- Python 3.10+
- httpx>=0.27.0 (HTTP client for LLM API calls)
- pyyaml>=6.0 (YAML configuration support)
- matplotlib>=3.5.0 (for GUI visualization)
- openai>=1.0.0 (optional, for OpenAI provider)
- GLM-4.7-Flash or OpenAI API key (see `.env` setup)

See `requirements.txt` for full dependency list.

## Documentation

- `docs/ORGANELLE_SYSTEM.md` - **NEW:** Multi-agent cellular architecture
- `biotic/README.md` - This file - Complete Biotic documentation
- `docs/BION_CELL_INTERACTION.md` - How AI interacts with cells
- `docs/REVIEW_AND_CLEANUP.md` - Development notes

## License

MIT License

---

**"Biology is the ultimate engineer."**
