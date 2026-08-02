import json
import sys
import tomllib
from pathlib import Path
import networkx as nx
from app.models import DependencyGraph, GraphEdge, GraphNode, NpmTreePackage
from app.services.process import run_command
from app.services.maven_adapter import MavenAdapter, MavenAdapterError


class GraphEngineError(RuntimeError):
    pass


async def build_dependency_graph(repo_path: Path) -> tuple[DependencyGraph, str]:
    maven = MavenAdapter()
    if maven.detects(repo_path):
        try:
            return await maven.build_graph(repo_path), maven.ecosystem
        except MavenAdapterError as exc:
            raise GraphEngineError(str(exc)) from exc
    if (repo_path / "package.json").exists():
        return await build_npm_graph(repo_path), "npm"
    if (repo_path / "requirements.txt").exists() or (repo_path / "pyproject.toml").exists():
        return await build_python_graph(repo_path), "PyPI"
    raise GraphEngineError(
        "No supported dependency manifest was found. PatchGuard supports Maven pom.xml, npm package.json, Python requirements.txt, and pyproject.toml."
    )


async def build_npm_graph(repo_path: Path) -> DependencyGraph:
    await run_command(["npm", "install"], repo_path, 180)
    output = await run_command(["npm", "ls", "--all", "--json"], repo_path, 120)
    npm_tree = json.loads(output)
    graph = nx.DiGraph()
    root_name = npm_tree.get("name", "root")
    root_id = f"{root_name}@{npm_tree.get('version', '0.0.0')}"
    graph.add_node(root_id, name=root_name, version=npm_tree.get("version", "0.0.0"), depth=0, paths=[[root_name]])
    root_package = NpmTreePackage.model_validate(npm_tree)
    for dependency_name, dependency in root_package.dependencies.items():
        add_npm_dependency(graph, root_id, dependency_name, dependency, 1, [root_name])
    return serialize_graph(graph, "npm")


async def build_python_graph(repo_path: Path) -> DependencyGraph:
    project_name, project_version = read_python_project_metadata(repo_path)
    report_path = repo_path / ".patchguard-pip-report.json"
    command = [sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed", "--quiet", "--disable-pip-version-check", "--report", str(report_path)]
    if (repo_path / "requirements.txt").exists():
        command.extend(["-r", "requirements.txt"])
    else:
        command.append(".")
    try:
        await run_command(command, repo_path, 180)
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise GraphEngineError(f"Python dependency resolution failed: {exc}") from exc
    finally:
        report_path.unlink(missing_ok=True)
    graph = nx.DiGraph()
    root_id = f"{project_name}@{project_version}"
    graph.add_node(root_id, name=project_name, version=project_version, depth=0, paths=[[project_name]])
    for item in report.get("install", []):
        metadata = item.get("metadata", {})
        name = metadata.get("name")
        version = metadata.get("version")
        if not name or not version:
            continue
        node_id = f"{name}@{version}"
        graph.add_node(node_id, name=name, version=version, depth=1, paths=[[project_name, name]])
        graph.add_edge(root_id, node_id, type="depends_on")
    return serialize_graph(graph, "PyPI")


def read_python_project_metadata(repo_path: Path) -> tuple[str, str]:
    pyproject_path = repo_path / "pyproject.toml"
    if pyproject_path.exists():
        try:
            project = tomllib.loads(pyproject_path.read_text(encoding="utf-8")).get("project", {})
            return str(project.get("name", repo_path.name)), str(project.get("version", "0.0.0"))
        except (OSError, tomllib.TOMLDecodeError):
            pass
    return repo_path.name, "0.0.0"


def add_npm_dependency(graph: nx.DiGraph, parent_id: str, package_name: str, package_data: NpmTreePackage, depth: int, parent_path: list[str]) -> None:
    version = package_data.version or "unknown"
    path_from_root = [*parent_path, package_name]
    node_id = f"{package_name}@{version}"
    if graph.has_node(node_id):
        node_data = graph.nodes[node_id]
        node_data["depth"] = min(int(node_data["depth"]), depth)
        if path_from_root not in node_data["paths"]:
            node_data["paths"].append(path_from_root)
    else:
        graph.add_node(node_id, name=package_name, version=version, depth=depth, paths=[path_from_root])
    graph.add_edge(parent_id, node_id, type="depends_on")
    for child_name, child_data in package_data.dependencies.items():
        add_npm_dependency(graph, node_id, child_name, child_data, depth + 1, path_from_root)


def serialize_graph(graph: nx.DiGraph, ecosystem: str) -> DependencyGraph:
    nodes = [
        GraphNode(id=node_id, name=str(data["name"]), version=str(data["version"]), depth=int(data["depth"]), paths=list(data["paths"]), ecosystem=ecosystem)
        for node_id, data in graph.nodes(data=True)
    ]
    edges = [GraphEdge(source=str(source), target=str(target)) for source, target in graph.edges()]
    return DependencyGraph(nodes=nodes, edges=edges)
