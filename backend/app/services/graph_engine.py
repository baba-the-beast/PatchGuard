import json
from pathlib import Path
import networkx as nx
from app.models import DependencyGraph, GraphEdge, GraphNode, NpmTreePackage
from app.services.process import run_command


class GraphEngineError(RuntimeError):
    pass


async def build_dependency_graph(repo_path: Path) -> DependencyGraph:
    package_json = repo_path / "package.json"
    if not package_json.exists():
        raise GraphEngineError("package.json was not found")

    await run_command(["npm", "install"], repo_path, 180)
    output = await run_command(["npm", "ls", "--all", "--json"], repo_path, 120)
    npm_tree = json.loads(output)
    graph = nx.DiGraph()
    root_id = f"{npm_tree.get('name', 'root')}@{npm_tree.get('version', '0.0.0')}"
    graph.add_node(
        root_id,
        name=npm_tree.get("name", "root"),
        version=npm_tree.get("version", "0.0.0"),
        depth=0,
        paths=[[npm_tree.get("name", "root")]],
    )
    root_package = NpmTreePackage.model_validate(npm_tree)
    for dependency_name, dependency in root_package.dependencies.items():
        add_dependency(graph, root_id, dependency_name, dependency, 1, [npm_tree.get("name", "root")])
    return serialize_graph(graph)


def add_dependency(
    graph: nx.DiGraph,
    parent_id: str,
    package_name: str,
    package_data: NpmTreePackage,
    depth: int,
    parent_path: list[str],
) -> None:
    version = package_data.version or "unknown"
    path_from_root = [*parent_path, package_name]
    node_id = f"{package_name}@{version}"
    if graph.has_node(node_id):
        node_data = graph.nodes[node_id]
        node_data["depth"] = min(int(node_data["depth"]), depth)
        if path_from_root not in node_data["paths"]:
            node_data["paths"].append(path_from_root)
    else:
        graph.add_node(
            node_id,
            name=package_name,
            version=version,
            depth=depth,
            paths=[path_from_root],
        )
    graph.add_edge(parent_id, node_id, type="depends_on")
    for child_name, child_data in package_data.dependencies.items():
        add_dependency(graph, node_id, child_name, child_data, depth + 1, path_from_root)


def serialize_graph(graph: nx.DiGraph) -> DependencyGraph:
    nodes = [
        GraphNode(
            id=node_id,
            name=str(data["name"]),
            version=str(data["version"]),
            depth=int(data["depth"]),
            paths=list(data["paths"]),
        )
        for node_id, data in graph.nodes(data=True)
    ]
    edges = [
        GraphEdge(source=str(source), target=str(target))
        for source, target in graph.edges()
    ]
    return DependencyGraph(nodes=nodes, edges=edges)
