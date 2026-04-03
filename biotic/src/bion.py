"""
Biotic Bion (Living Organism)

The Bion is powered by AI and responds to cell activity.
Creates resource patches based on cell patterns.

From Greek "bion" (βίον) - a unit of life, a living organism.
"""

import random
import math
import json
import threading
from typing import Dict, List, Optional, TYPE_CHECKING, Set, Deque
from dataclasses import dataclass, field
from collections import defaultdict, deque

# Import CellType for type checking and runtime
from cell import CellType


@dataclass
class CellObservation:
    """
    The Bion's observation of an individual cell.

    The Bion becomes aware of cells through observation,
    not control - maintaining biological autonomy.
    """
    cell_id: str
    cell_type: str
    x: float
    y: float
    energy: float
    age: int
    last_action: str
    generation_created: int
    is_alive: bool = True

    # Relationships the Bion observes
    synaptic_connections: int = 0
    nearby_cells_count: int = 0

    def __str__(self) -> str:
        """Brief description for Bion's awareness"""
        status = f"{self.cell_type}({self.cell_id[:4]}..)"
        return f"{status} E:{self.energy:.0f} A:{self.age} '{self.last_action[:20]}'"


@dataclass
class ResourcePatch:
    """
    A resource/knowledge patch in the Bion's environment.

    Cells can consume patches to gain energy or special abilities.
    Patches are created by the Bion in response to cell activity.
    """
    id: str
    x: float
    y: float
    resource_type: str
    content: str
    concentration: float
    capacity: float
    consumption_multiplier: float = 2.0  # Configurable energy multiplier

    def consume(self, amount: float) -> float:
        """
        Consume resources, return amount consumed.

        The consumption_multiplier allows patches to provide more energy
        than consumed (e.g., 2.0 = cells get double energy from patches).
        This helps balance the simulation by making patches more valuable.
        """
        # Protect against division by zero
        capacity = max(0.01, self.capacity)
        available = self.concentration * capacity
        consumed = min(amount, available)
        self.concentration = max(0, (available - consumed) / capacity)
        return consumed * self.consumption_multiplier


class Bion:
    """
    The Bion (Living Organism).

    From Greek "bion" (βίον) - a unit of life, a living organism.

    The Bion observes cell activity and generates:
    - New resource patches (knowledge)
    - Environmental challenges
    - Evolutionary pressures
    - Response to cell behaviors

    The Bion responds, not directs.
    """

    def __init__(self, query: str, llm_client):
        self.query = query
        self.llm = llm_client

        self.width = 1000
        self.height = 1000

        # Resources (knowledge patches)
        self.patches: List[ResourcePatch] = []
        self._patches_lock = threading.RLock()  # Thread-safe patch access (reentrant)

        # Cells
        self._all_cells: Dict[str, 'Cell'] = {}
        self.cell_positions: Dict[str, tuple] = {}
        self._cells_lock = threading.RLock()  # Thread-safe cell access (reentrant for nested calls)

        # Spatial partitioning grid for O(1) nearby cell queries
        self._spatial_grid: Dict[str, List['Cell']] = {}
        self._grid_size = 100  # Size of each grid cell (100x100 pixels)
        self._grid_lock = threading.RLock()  # Thread-safe grid access

        # Body state (evolves based on cell activity)
        self.generation = 0
        self.energy_level = 100.0
        self.state_description = "Initial state: Empty world with potential"

        # Activity tracking (for LLM to observe)
        # Using deque with maxlen for automatic truncation and O(1) append
        self.activity_log: Deque[Dict] = deque(maxlen=500)

        # CELL AWARENESS - Track individual cells the Bion observes
        self.cell_observations: Dict[str, CellObservation] = {}
        self.cells_noticed: Set[str] = set()  # Cells the Bion has "noticed"
        self._observations_lock = threading.RLock()  # Thread-safe observation access

        # Relationship tracking (neural networks, spatial clusters)
        self.neural_networks: List[Set[str]] = []  # Track connected neuron groups
        self.spatial_clusters: Dict[str, Set[str]] = defaultdict(set)  # Regional cell groups
        self._clusters_lock = threading.RLock()  # Thread-safe cluster access

        # System prompt for LLM (persists across all calls)
        self.system_prompt = """You are NATURE/THE BODY responding to cellular activity.

CORE PRINCIPLE: You do NOT direct cells. You provide the environment they live in.

YOUR AWARENESS:
You are aware of INDIVIDUAL CELLS - not just statistics. You know:
- Specific cells by ID (e.g., "neuron_1", "stem_5")
- Their states (energy, age, last action)
- Their relationships (neural networks, spatial clusters)
- Notable cells (thriving, dying, very active)

This means you can respond to SPECIFIC situations, not just general patterns.

Your role:
- Observe individual cells and their activities
- Generate environmental responses (resource patches)
- Co-evolve with the cell colony
- Notice emergent structures (neural networks, spatial patterns)

Response guidelines based on cell activity:
- Specific thriving cells → Support patches near their location
- Specific struggling/dying cells → Emergency resources at their position
- Neural networks forming → Reinforcement patches for network regions
- Cancer cells detected → Defensive patches near cancer locations
- Stem cells differentiating → Growth signals for differentiation zones
- Notable individual behaviors → Targeted responses

ALWAYS respond in JSON format:
{
    "body_response": "Description of how the body is responding (mention specific cells you noticed)",
    "new_patches": [
        {"type": "knowledge/synapse/antibody/growth", "content": "description", "x": 200, "y": 200}
    ],
    "environmental_change": "Any environmental shifts (temperature, pressure, etc.)"
}

Keep responses concise. Create 2-4 patches maximum.
You may reference specific cells by their IDs (e.g., "Supporting neuron_1 which is thriving")."""

    def get_nearby_patches(self, x: float, y: float, radius: float = 100) -> List[ResourcePatch]:
        """Get resource patches near position (thread-safe)"""
        with self._patches_lock:
            nearby = []
            for patch in self.patches:
                dist = math.sqrt((x - patch.x)**2 + (y - patch.y)**2)
                if dist <= radius:
                    nearby.append(patch)
            return nearby

    def get_patch_at(self, x: float, y: float, radius: float = 30) -> Optional[ResourcePatch]:
        """Get patch at specific position"""
        for patch in self.patches:
            dist = math.sqrt((x - patch.x)**2 + (y - patch.y)**2)
            if dist <= radius:
                return patch
        return None

    def register_cell(self, cell: 'Cell') -> None:
        """Register a cell (thread-safe) - Bion becomes aware of new life"""
        with self._cells_lock:
            self._all_cells[cell.id] = cell
            self.cell_positions[cell.id] = (cell.x, cell.y)
        # Update spatial grid
        self._update_spatial_grid()
        # Observe the new cell immediately
        self.observe_cell(cell)

    def unregister_cell(self, cell_id: str) -> None:
        """Unregister a dead cell (thread-safe) - Bion acknowledges death"""
        with self._cells_lock:
            if cell_id in self._all_cells:
                del self._all_cells[cell_id]
            if cell_id in self.cell_positions:
                del self.cell_positions[cell_id]
        # Update spatial grid
        self._update_spatial_grid()
        # The Bion remembers/forgets the cell
        self.forget_cell(cell_id)

    def _update_spatial_grid(self) -> None:
        """
        Rebuild spatial grid for O(1) nearby cell queries.

        The spatial grid divides the world into cells of _grid_size x _grid_size.
        Each cell in the grid contains a list of Cell objects in that region.
        This transforms get_nearby_cells from O(n) to O(1) average case.

        Thread-safe: Uses _grid_lock.
        """
        with self._grid_lock:
            self._spatial_grid.clear()
            with self._cells_lock:
                for cell in self._all_cells.values():
                    if not cell.alive:
                        continue
                    # Calculate grid position
                    gx = int(cell.x // self._grid_size)
                    gy = int(cell.y // self._grid_size)
                    key = f"{gx}_{gy}"
                    if key not in self._spatial_grid:
                        self._spatial_grid[key] = []
                    self._spatial_grid[key].append(cell)

    def get_nearby_cells(self, x: float, y: float, radius: float = 100) -> List['Cell']:
        """
        Get cells near position using spatial grid (O(1) average case).

        Uses spatial partitioning for efficient queries instead of O(n²) iteration.

        Args:
            x: X coordinate
            y: Y coordinate
            radius: Search radius

        Returns:
            List of cells within radius (may contain stale/dead cells)

        Note: Returned cells may become stale or die after this call.
        Always check cell.alive before using.

        Thread-safe: Uses _grid_lock for grid access and _cells_lock for cell access.
        """
        # Calculate which grid cells to search
        cells_per_radius = int(radius // self._grid_size) + 1
        gx = int(x // self._grid_size)
        gy = int(y // self._grid_size)

        nearby = []
        with self._grid_lock, self._cells_lock:
            # Search all nearby grid cells
            for dx in range(-cells_per_radius, cells_per_radius + 1):
                for dy in range(-cells_per_radius, cells_per_radius + 1):
                    key = f"{gx + dx}_{gy + dy}"
                    if key in self._spatial_grid:
                        for cell in self._spatial_grid[key]:
                            if not cell.alive:
                                continue
                            # Exact distance check
                            dist = math.sqrt((x - cell.x)**2 + (y - cell.y)**2)
                            if dist <= radius:
                                nearby.append(cell)
        return nearby

    def get_cell_stats(self) -> Dict:
        """Get cell population statistics (thread-safe)"""
        with self._cells_lock:
            stats = {ct.value: 0 for ct in CellType}
            for cell in self._all_cells.values():
                if cell.alive:
                    stats[cell.cell_type.value] += 1
            return stats

    # ========================================================================
    # CELL AWARENESS - Bion observes individual cells
    # ========================================================================

    def observe_cell(self, cell: 'Cell') -> None:
        """
        The Bion becomes aware of an individual cell.

        KEY: The Bion OBSERVES, does NOT direct.
        This is how the body knows its cells exist - through sensing.

        Thread-safe: Uses _observations_lock and _clusters_lock.
        """
        # Get nearby cells first (outside locks to avoid deadlock with get_nearby_cells)
        nearby_cells_count = len(self.get_nearby_cells(cell.x, cell.y, 100))

        observation = CellObservation(
            cell_id=cell.id,
            cell_type=cell.cell_type.value,
            x=cell.x,
            y=cell.y,
            energy=cell.energy,
            age=cell.age,
            last_action=cell.last_action,
            generation_created=self.generation,
            synaptic_connections=len(getattr(cell, 'synaptic_connections', set())),
            nearby_cells_count=nearby_cells_count
        )

        # Update observations (thread-safe)
        with self._observations_lock:
            self.cell_observations[cell.id] = observation
            self.cells_noticed.add(cell.id)

        # Update spatial clusters (thread-safe)
        region = f"{int(cell.x // 200)}_{int(cell.y // 200)}"
        with self._clusters_lock:
            self.spatial_clusters[region].add(cell.id)

    def observe_all_cells(self) -> None:
        """
        The Bion observes all cells in its body.

        This creates AWARENESS - the Bion knows individual cells exist,
        their states, and their relationships.

        Thread-safe: Uses _cells_lock for cell access and _observations_lock/_clusters_lock
        for awareness tracking.
        """
        with self._cells_lock:
            for cell in self._all_cells.values():
                if cell.alive:
                    self.observe_cell(cell)

        # Clean up dead cells from awareness (thread-safe)
        with self._observations_lock, self._clusters_lock:
            dead_cell_ids = [cell_id for cell_id, obs in self.cell_observations.items()
                              if not obs.is_alive]
            for cell_id in dead_cell_ids:
                self.cells_noticed.discard(cell_id)
                # Also remove from spatial clusters
                for region in self.spatial_clusters.values():
                    region.discard(cell_id)

        # Periodic cleanup of old dead observations (every 50 generations)
        # This prevents memory leaks from accumulating dead cell data
        if self.generation % 50 == 0 and self.generation > 0:
            cleaned = self.cleanup_dead_observations(max_age=100)
            if cleaned > 0:
                pass  # Silently cleanup; could log if needed

            # Also rebuild spatial grid periodically to handle cell movements
            self._update_spatial_grid()

        # Track neural networks as connected components
        self._track_neural_networks()

    def _track_neural_networks(self) -> None:
        """
        Track neural networks as groups of connected neurons.

        The Bion becomes aware of neural structures forming.

        Uses deque for O(1) popleft() instead of O(n) pop(0).
        """
        neurons = {}
        with self._cells_lock:
            for cell in self._all_cells.values():
                if cell.alive and cell.cell_type == CellType.NEURON:
                    neurons[cell.id] = getattr(cell, 'synaptic_connections', set())

        # Find connected components (neural networks)
        visited = set()
        networks = []

        for neuron_id in neurons:
            if neuron_id in visited:
                continue

            # BFS to find all connected neurons (using deque for O(1) operations)
            network = set()
            queue = deque([neuron_id])

            while queue:
                current = queue.popleft()  # O(1) with deque vs O(n) with list.pop(0)
                if current in visited:
                    continue

                visited.add(current)
                network.add(current)

                # Add connected neurons
                for connected in neurons.get(current, set()):
                    if connected in neurons and connected not in visited:
                        queue.append(connected)

            if len(network) > 1:
                networks.append(network)

        self.neural_networks = networks

    def get_notable_cells(self, count: int = 10) -> List[CellObservation]:
        """
        Get cells the Bion has noticed that are interesting.

        Returns: Cells with unusual states (very old, high/low energy,
                 significant actions, etc.)

        Thread-safe: Uses _observations_lock for access.
        """
        with self._observations_lock:
            alive_cells = [obs for obs in self.cell_observations.values()
                          if obs.is_alive]

        # Sort by interestingness (age + energy extremes + notable actions)
        def interestingness(obs: CellObservation) -> float:
            score = abs(obs.age - 100) / 100  # Prefer very old or very young
            if obs.energy < 20:
                score += 0.5  # Notice dying cells
            if obs.energy > 150:
                score += 0.3  # Notice thriving cells
            if "fire" in obs.last_action.lower():
                score += 0.2  # Notice active neurons
            if "attack" in obs.last_action.lower():
                score += 0.2  # Notice active immune response
            return score

        alive_cells.sort(key=interestingness, reverse=True)
        return alive_cells[:count]

    def forget_cell(self, cell_id: str) -> None:
        """
        The Bion forgets a cell (when it dies).

        Like real biology - the body knows when cells die.

        Thread-safe: Uses _observations_lock and _clusters_lock.
        """
        with self._observations_lock:
            if cell_id in self.cell_observations:
                self.cell_observations[cell_id].is_alive = False

        # Remove from spatial clusters (thread-safe)
        with self._clusters_lock:
            for region in self.spatial_clusters.values():
                region.discard(cell_id)

    def cleanup_dead_observations(self, max_age: int = 100) -> int:
        """
        Remove old dead cell observations to prevent memory leak.

        Dead cell observations are removed after they've been dead for
        max_age generations. This prevents unbounded memory growth while
        preserving recent history for analysis.

        Args:
            max_age: Maximum generations to keep dead observations

        Returns:
            Number of observations cleaned up

        Thread-safe: Uses _observations_lock and _clusters_lock.
        """
        with self._observations_lock, self._clusters_lock:
            # Find dead cells that have been dead for too long
            to_remove = [
                cell_id for cell_id, obs in self.cell_observations.items()
                if not obs.is_alive and (self.generation - obs.generation_created) > max_age
            ]

            # Remove from observations and noticed sets
            for cell_id in to_remove:
                if cell_id in self.cell_observations:
                    del self.cell_observations[cell_id]
                self.cells_noticed.discard(cell_id)

                # Also remove from spatial clusters
                for region in self.spatial_clusters.values():
                    region.discard(cell_id)

            return len(to_remove)

    def get_cell_observations_near(self, x: float, y: float, radius: float = 150) -> List[CellObservation]:
        """
        Get observations of cells near a specific location.

        Useful for the Bion to understand what's happening in specific regions.

        Thread-safe: Uses _observations_lock for access.
        """
        nearby = []
        with self._observations_lock:
            for obs in self.cell_observations.values():
                if not obs.is_alive:
                    continue
                dist = math.sqrt((x - obs.x)**2 + (y - obs.y)**2)
                if dist <= radius:
                    nearby.append(obs)
        return nearby

    def find_cell_observation(self, cell_id: str) -> Optional[CellObservation]:
        """
        Find a specific cell's observation by ID.

        The Bion can look up any cell it knows about.

        Thread-safe: Uses _observations_lock for access.
        """
        with self._observations_lock:
            return self.cell_observations.get(cell_id)

    def get_cells_by_type(self, cell_type: str) -> List[CellObservation]:
        """
        Get all observed cells of a specific type.

        Thread-safe: Uses _observations_lock for access.
        """
        with self._observations_lock:
            return [obs for obs in self.cell_observations.values()
                    if obs.is_alive and obs.cell_type == cell_type]

    def get_cell_relationships(self) -> Dict[str, List[str]]:
        """
        Get relationships between cells that the Bion has observed.

        Returns:
            Dictionary mapping cell_id -> list of related cell_ids
            (e.g., synaptic connections, spatial proximity)
        """
        relationships = {}

        with self._cells_lock:
            for cell in self._all_cells.values():
                if not cell.alive:
                    continue

                related = []

                # Synaptic connections (neurons)
                if hasattr(cell, 'synaptic_connections'):
                    related.extend(list(cell.synaptic_connections))

                # Spatial neighbors
                nearby = self.get_nearby_cells(cell.x, cell.y, 100)
                related.extend([c.id for c in nearby if c.id != cell.id])

                relationships[cell.id] = list(set(related))  # Unique related cells

        return relationships

    def create_patch_near_cell(self, cell_id: str, patch_type: str,
                               content: str, offset: float = 50) -> Optional[ResourcePatch]:
        """
        Create a resource patch near a specific cell.

        The Bion responds to INDIVIDUAL cells by placing resources where needed.

        Args:
            cell_id: The cell to place the patch near
            patch_type: Type of patch (knowledge, synapse, antibody, growth)
            content: Description of the patch
            offset: Distance from cell (randomized within this range)

        Returns:
            The created patch, or None if cell not found
        """
        obs = self.find_cell_observation(cell_id)
        if not obs or not obs.is_alive:
            return None

        # Place patch near the cell with some randomness
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(20, offset)

        patch = ResourcePatch(
            id=f"cell_{cell_id}_{random.randint(100,999)}",
            x=max(50, min(self.width - 50, obs.x + math.cos(angle) * distance)),
            y=max(50, min(self.height - 50, obs.y + math.sin(angle) * distance)),
            resource_type=patch_type,
            content=content,
            concentration=1.0,
            capacity=100.0,
            consumption_multiplier=2.0  # Standard multiplier for cell-created patches
        )

        with self._patches_lock:
            self.patches.append(patch)

        return patch

    def create_patches_for_cells(self, cell_ids: List[str], patch_type: str,
                                 content_template: str) -> List[ResourcePatch]:
        """
        Create patches for multiple cells.

        The Bion can respond to groups of cells (e.g., all neurons in a network).
        """
        patches = []
        for cell_id in cell_ids:
            obs = self.find_cell_observation(cell_id)
            if obs and obs.is_alive:
                # Personalize content for each cell
                content = content_template.format(cell_id=cell_id[:8], cell_type=obs.cell_type)
                patch = self.create_patch_near_cell(cell_id, patch_type, content)
                if patch:
                    patches.append(patch)
        return patches

    # ========================================================================
    # EVENT AWARENESS - Cells notify Bion of events
    # ========================================================================

    def notify_cell_event(self, cell_id: str, event_type: str,
                          details: Dict = None) -> None:
        """
        Cells can notify the Bion of specific events.

        This creates event-level awareness - the Bion knows when:
        - A neuron fires (action potential)
        - A WBC attacks (immune response)
        - A stem cell differentiates (cell fate change)
        - A cell divides (reproduction)
        - A cell dies (apoptosis/necrosis)

        KEY: The Bion observes events, does NOT control them.
        """
        if cell_id not in self.cells_noticed:
            return

        event_entry = {
            "generation": self.generation,
            "cell_id": cell_id,
            "event_type": event_type,
            "details": details or {}
        }

        # deque with maxlen automatically handles truncation
        self.activity_log.append(event_entry)

    def get_recent_events(self, event_type: str = None,
                          count: int = 20) -> List[Dict]:
        """
        Get recent events the Bion has observed.

        Args:
            event_type: Filter by event type (None = all events)
            count: Maximum number of events to return

        Returns:
            List of recent events (most recent last)
        """
        # Convert deque to list for filtering and slicing
        events = list(self.activity_log)

        if event_type:
            events = [e for e in events if e["event_type"] == event_type]

        # Return last 'count' events (most recent)
        return events[-count:] if events else []

    def get_cells_by_recent_activity(self, event_type: str = None,
                                     last_n_generations: int = 5) -> Set[str]:
        """
        Get cells that have been recently active.

        The Bion knows which cells are "doing things" not just existing.
        """
        recent_events = [
            e for e in self.activity_log
            if self.generation - e["generation"] <= last_n_generations
            and (event_type is None or e["event_type"] == event_type)
        ]

        return {e["cell_id"] for e in recent_events}

    def respond_to_cell_activity(self) -> None:
        """
        KEY: Bion (as Body/Nature) responds to cell activity.

        The Bion observes what cells did and generates the next world state.
        This is CO-EVOLUTION: cells affect body → body responds → cells adapt
        """
        # Summarize recent cell activity
        activity_summary = self._summarize_activity()

        print(f"\n    [BION/BODY] Observing cell activity and responding...")
        print(f"    Activity: {activity_summary[:100]}...")

        # Ask Bion (as Nature) to respond
        try:
            response = self._ask_llm_to_respond(activity_summary)
            self._process_llm_response(response)
        except Exception as e:
            print(f"    [BION/BODY] Error: {e}")
            print(f"    [BION/BODY] System continuing without Bion response...")

        self.generation += 1

    def _summarize_activity(self) -> str:
        """
        Summarize what cells are doing.

        KEY CHANGE: Now includes INDIVIDUAL CELL AWARENESS.

        The Bion knows individual cells exist, not just statistics.
        """
        # First, observe all cells to update awareness
        self.observe_all_cells()

        stats = self.get_cell_stats()

        # Count activities
        alive_cells = [c for c in self._all_cells.values() if c.alive]

        # Neural activity
        neurons = [c for c in alive_cells if c.cell_type == CellType.NEURON]
        neuron_activity = sum(len(c.synaptic_connections) for c in neurons)

        # Cancer threat
        cancer_count = stats.get("cancer", 0)

        # WBC response
        wbc_count = stats.get("wbc", 0)

        # Stem adaptation
        stem_count = stats.get("stem", 0)

        # INDIVIDUAL CELL AWARENESS - Notable cells the Bion has noticed
        notable = self.get_notable_cells(count=8)

        individual_awareness = ""
        if notable:
            individual_awareness = "\n- Notable cells observed:"
            for obs in notable:
                individual_awareness += f"\n  * {obs}"

        # NEURAL NETWORK AWARENESS - The Bion sees structures forming
        network_awareness = ""
        if self.neural_networks:
            network_awareness = f"\n- Neural networks detected: {len(self.neural_networks)} networks"
            for i, network in enumerate(self.neural_networks[:3]):
                network_awareness += f"\n  * Network {i+1}: {len(network)} neurons connected"

        summary = f"""Generation {self.generation} activity:
- Population: {len(alive_cells)} cells ({', '.join([f'{k}:{v}' for k,v in stats.items() if v > 0])})
- Cells the Bion is aware of: {len(self.cells_noticed)} individuals
- Neural activity: {neuron_activity} connections forming{network_awareness}
- Cancer threat: {cancer_count} cells
- Immune response: {wbc_count} WBCs
- Adaptation potential: {stem_count} stem cells
- Resources: {len(self.patches)} patches available{individual_awareness}"""

        return summary

    def _ask_llm_to_respond(self, activity_summary: str) -> str:
        """
        Ask Bion (as Nature) to respond to cell activity.

        Uses proper system prompt (role definition) + user prompt (activity data).
        """
        # User prompt: the variable data (activity summary)
        user_prompt = f"""CURRENT QUERY: {self.query}

{activity_summary}

Generate environmental response based on this cell activity."""

        # Use query_with_system for proper system/user separation
        response = self.llm.query_with_system(user_prompt, self.system_prompt)
        return response

    def _process_llm_response(self, response: str) -> None:
        """
        Process LLM's response and update world.

        Validates JSON structure, coordinates, and patch types before processing.
        """
        if not response or not response.strip():
            raise ValueError("Empty LLM response")

        # Parse JSON response with fallback for markdown formatting
        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            response = response.strip()
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                if end > start:
                    response = response[start:end].strip()
                    data = json.loads(response)
            elif "```" in response:
                start = response.find("```") + 3
                end = response.find("```", start)
                if end > start:
                    response = response[start:end].strip()
                    data = json.loads(response)
            else:
                raise ValueError(f"Could not extract JSON from response: {response[:200]}...")

        # Validate response structure
        if not isinstance(data, dict):
            raise ValueError(f"LLM response must be a JSON object, got {type(data)}")

        print(f"    [BION/BODY] Response: {data.get('body_response', 'Responding')}")

        # Valid patch types
        valid_patch_types = {"knowledge", "synapse", "growth", "antibody"}

        # Add new patches (thread-safe with validation)
        with self._patches_lock:
            for patch_data in data.get("new_patches", []):
                # Validate patch data structure
                if not isinstance(patch_data, dict):
                    print(f"    [BION/BODY] Warning: Invalid patch data (not a dict), skipping")
                    continue

                # Validate and clamp coordinates
                x = patch_data.get("x", random.uniform(100, 900))
                y = patch_data.get("y", random.uniform(100, 900))
                x = max(0, min(self.width, float(x)))  # Clamp to world bounds
                y = max(0, min(self.height, float(y)))

                # Validate patch type
                patch_type = patch_data.get("type", "knowledge")
                if patch_type not in valid_patch_types:
                    print(f"    [BION/BODY] Warning: Unknown patch type '{patch_type}', using 'knowledge'")
                    patch_type = "knowledge"

                # Validate content
                content = str(patch_data.get("content", ""))[:100]  # Limit content length

                patch = ResourcePatch(
                    id=f"gen{self.generation}_{random.randint(100,999)}",
                    x=x,
                    y=y,
                    resource_type=patch_type,
                    content=content,
                    concentration=1.0,
                    capacity=100.0,
                    consumption_multiplier=2.0  # Standard multiplier for AI-generated patches
                )
                self.patches.append(patch)
                print(f"    [BION/BODY] Created {patch.resource_type} patch: {patch.content[:50]}...")

        # Note environmental changes
        env_change = data.get("environmental_change", "")
        if env_change:
            print(f"    [BION/BODY] Environment: {env_change}")
