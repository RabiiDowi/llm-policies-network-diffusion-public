"""Per-graph fixed context shared by all arms and draws: graph, seeds, interests, roles."""

from dataclasses import dataclass

from . import agents
from .networks import generate
from .streams import graph_key, stream


@dataclass(frozen=True)
class GraphContext:
    key: dict
    graph: object
    seeds: tuple
    interests: tuple
    roles: dict          # placement -> tuple of roles
    largest_component: int


def build_context(config, topology, size, realization, topics, seed_fraction=None,
                  interests_per_agent=None):
    key = graph_key(topology, size, realization)
    parameters = {**config["network"]["topologies"], **config["network"].get("sensitivity_topologies", {})}[topology]
    graph = generate(topology, size, stream("graph", **key), parameters)
    seeds_cfg = config["seeds"]
    seeds = agents.select_seeds(graph, key, seed_fraction or seeds_cfg["fraction"],
                                seeds_cfg["minimum"], seeds_cfg["degree_fraction"])
    interests = agents.assign_interests(key, size, topics,
                                        interests_per_agent or config["agents"]["interests_per_agent"])
    roles = {placement: agents.assign_roles(graph, key, placement)
             for placement in config["agents"]["placements"]}
    return GraphContext(key, graph, seeds, interests, roles, graph.largest_component_size())
