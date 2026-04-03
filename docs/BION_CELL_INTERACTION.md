# Bion Interacts with Cells in Biotic

## The Architecture

<img src="./concept.png">

<img src="./biotic-lifecycle.png">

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
- ✅ Follow ONLY biological rules
- ✅ Sense environment (patches from AI)
- ✅ Respond autonomously (fire, divide, attack)
- ✅ Genome determines traits, epigenetics modulates expression

## Example Evolution
<img src="./bion_evolution_scenarios.png">

```
GENERATION 0:
  [Cells] Living autonomously...
    [NEURON] Fires (threshold from genome reached)
    [CANCER] Divides (reproduction_rate gene high)
    [WBC] Patrolling

  [BION] Summarizes activity:
    "Population: 14 cells
     Neural activity: 2 connections forming
     Cancer threat: 1 cell
     Resources: 0 patches"

  [AI] Observes and responds:
    "I sense cancer threat. Creating antibody patches
     to strengthen immune response."

  [BION] Creates 2 antibody patches at random locations

GENERATION 1:
  [Cells] Living autonomously...
    [WBC] Finds antibody patch! Energy boosted
    [WBC] Attacks cancer! (attack_power gene expressed)
    [NEURON] Fires (threshold from genome)

  [BION] Summarizes activity:
    "Population: 14 cells
     Neural activity: 5 connections forming
     Cancer threat: 2 cells (but under attack)
     Resources: 2 patches"

  [AI] Observes and responds:
    "Good defense. Creating synapse patches to
     support neural network formation."

  [BION] Creates 2 synapse patches

...and so on...
```

## The Prompt Sent to AI

```python
system_prompt = """You are NATURE/THE BION responding to cellular activity.

CORE PRINCIPLE: You do NOT direct cells. You provide the environment they live in.

Response guidelines based on cell activity:
- Cells thriving (growing, connecting) → Abundant resources (knowledge patches)
- Cancer winning (growing fast) → Defensive resources (antibodies, immune boosters)
- Neurons connecting (synaptic activity) → Synaptic reinforcement patches
- Stem cells active (differentiation) → Growth factor signals
- WBCs losing (cancer spreading) → Emergency immune resources

ALWAYS respond in JSON format:
{
    "body_response": "Description of how the body is responding",
    "new_patches": [
        {"type": "knowledge/synapse/antibody/growth",
          "content": "description",
          "x": 200, "y": 200}
    ],
    "environmental_change": "Any environmental shifts"
}"""
```

## What Cells See (NOT AI Messages)

Cells **NEVER** see the AI response directly. They only see:

1. **Resource Patches** (created by AI via Bion)
   ```python
   nearby_patches = bion.get_nearby_patches(x, y, 100)
   for patch in nearby_patches:
       if patch.resource_type == "synapse":
           neuron.membrane_potential += patch.concentration * 10
   ```

2. **Other Cells** (positions, types, states)
   ```python
   nearby_cells = bion.get_nearby_cells(x, y, 80)
   cancer_cells = [c for c in nearby_cells if c.type == CANCER]
   if cancer_cells:
       wbc.attack()
   ```

3. **Epigenetic Changes** (from environment)
   ```python
   # Crowding, abundance, stress affect gene expression
   cell._update_epigenetics_from_environment()
   # Traits recalculated based on genome + epigenetics
   ```

## This is True Co-Evolution

```
Cells → Create patterns (genome-influenced behaviors)
   ↓
AI → Observes patterns, generates environment
   ↓
Environment → Affects cell survival/reproduction
   ↓
Cells → Adapt (epigenetic + genetic changes), new patterns emerge
   ↓
AI → Observes new patterns, generates new environment
   ↓
...co-evolution over generations
```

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
