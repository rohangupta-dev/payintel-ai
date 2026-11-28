"""Knowledge graph of payment-operations entities (Day 18: knowledge graphs, GraphRAG).

Vector search finds text that SOUNDS similar. A knowledge graph answers questions
about CONNECTIONS: "which incidents caused E1045, and what happened afterwards?",
"which payments are affected by the same error as TX1002?". Those need hops across
relationships, which similarity search can't do reliably.

Here the graph is built in memory with networkx from curated triples
(data/graph/relations.json) plus transaction -> error code edges from the CSV.
`to_cypher()` exports the same graph as Cypher, to load into Neo4j.

Run:  uv run python -m payintel_ai.graph.knowledge_graph E1045
      uv run python -m payintel_ai.graph.knowledge_graph TX1002 --depth 3
      uv run python -m payintel_ai.graph.knowledge_graph --cypher > data/graph/payintel.cypher
"""

import argparse
import json
from pathlib import Path

import networkx as nx

from payintel_ai import payment_service

RELATIONS_PATH = "data/graph/relations.json"
TRANSACTIONS_PATH = "data/transactions.csv"


def build_graph(relations_path: str = RELATIONS_PATH, transactions_path: str = TRANSACTIONS_PATH) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    for subject, relation, obj in json.loads(Path(relations_path).read_text(encoding="utf-8"))["triples"]:
        g.add_edge(subject, obj, relation=relation)
    for tx in payment_service.get_failed_transactions(transactions_path):
        g.add_edge(tx["transaction_id"], tx["error_code"], relation="FAILED_WITH")
    return g


def explore(g: nx.MultiDiGraph, entity: str, depth: int = 2) -> list[tuple[str, str, str]]:
    """All relationships within `depth` hops of an entity, in either direction."""
    match = next((n for n in g.nodes if n.lower() == entity.lower()), None)
    if match is None:
        return []
    nearby = nx.single_source_shortest_path_length(g.to_undirected(as_view=True), match, cutoff=depth)
    return sorted(
        {(u, data["relation"], v) for u, v, data in g.edges(data=True) if u in nearby and v in nearby}
    )


def to_cypher(g: nx.MultiDiGraph) -> str:
    """Export as Cypher MERGE statements for Neo4j."""
    def q(text: str) -> str:
        return text.replace("\\", "\\\\").replace("'", "\\'")

    lines = [f"MERGE (:Entity {{name: '{q(n)}'}});" for n in sorted(g.nodes)]
    for u, v, data in g.edges(data=True):
        lines.append(
            f"MATCH (a:Entity {{name: '{q(u)}'}}), (b:Entity {{name: '{q(v)}'}}) MERGE (a)-[:{data['relation']}]->(b);"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Explore the PayIntel knowledge graph")
    parser.add_argument("entity", nargs="?", default="E1045")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--cypher", action="store_true", help="print the whole graph as Cypher for Neo4j")
    args = parser.parse_args()

    g = build_graph()
    if args.cypher:
        print(to_cypher(g))
        return
    triples = explore(g, args.entity, args.depth)
    print(f"{len(triples)} relationships within {args.depth} hops of '{args.entity}':")
    for subject, relation, obj in triples:
        print(f"  ({subject}) -[{relation}]-> ({obj})")


if __name__ == "__main__":
    main()
