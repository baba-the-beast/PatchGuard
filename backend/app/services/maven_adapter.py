"""Maven ecosystem adapter.

The adapter owns Maven-specific detection, dependency resolution, direct dependency
patching, and verification.  Additional ecosystem adapters can implement the same
four entry points without adding more conditionals to the API layer.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from uuid import uuid4

import networkx as nx

from app.models import DependencyGraph, GraphEdge, GraphNode, PatchRecord, VulnerabilityRecord
from app.services.process import ProcessError, run_command


MAVEN_ECOSYSTEM = "Maven"


class MavenAdapter:
    ecosystem = MAVEN_ECOSYSTEM

    def detects(self, repo_path: Path) -> bool:
        return (repo_path / "pom.xml").is_file()

    async def build_graph(self, repo_path: Path) -> DependencyGraph:
        tree_path = repo_path / ".patchguard-maven-tree.tgf"
        command = maven_command(repo_path, "--batch-mode", "dependency:tree", "-DoutputType=tgf", f"-DoutputFile={tree_path.name}")
        try:
            await run_command(command, repo_path, 240)
            if not tree_path.exists():
                raise MavenAdapterError("Maven did not create a dependency tree")
            return parse_tgf_tree(tree_path.read_text(encoding="utf-8"), repo_path.name)
        except ProcessError:
            raise
        except (OSError, ValueError) as exc:
            raise MavenAdapterError(f"Maven dependency resolution failed: {exc}") from exc
        finally:
            tree_path.unlink(missing_ok=True)

    def generate_patch(
        self,
        scan_id: str,
        cve_id: str,
        node: GraphNode,
        vulnerability: VulnerabilityRecord,
        workspace_path: Path,
    ) -> PatchRecord:
        base = dict(
            patch_id=uuid4().hex,
            scan_id=scan_id,
            cve_id=cve_id,
            package=node.name,
            version=node.version,
            node_id=node.id,
            depth=node.depth,
            method="maven_bump",
            workspace_path=str(workspace_path),
        )
        if node.depth != 1:
            return PatchRecord(**base, status="needs_manual_review", reason="Maven transitive dependencies are not patched automatically")
        if not vulnerability.fixed_versions:
            return PatchRecord(**base, status="needs_manual_review", reason="OSV did not provide a fixed Maven version")

        pom_path = workspace_path / "pom.xml"
        try:
            tree = ET.parse(pom_path)
        except (OSError, ET.ParseError) as exc:
            return PatchRecord(**base, status="needs_manual_review", reason=f"Could not parse pom.xml: {exc}")
        dependency = find_direct_dependency(tree.getroot(), node.name)
        if dependency is None:
            return PatchRecord(**base, status="needs_manual_review", reason="Vulnerable package is not an explicit pom.xml dependency")
        version_element = child_element(dependency, "version")
        if version_element is None or not (version_element.text or "").strip():
            return PatchRecord(**base, status="needs_manual_review", reason="Dependency version is inherited or managed; PatchGuard will not modify it automatically")
        old_version = version_element.text.strip()
        if "${" in old_version:
            return PatchRecord(**base, status="needs_manual_review", reason="Dependency version is controlled by a Maven property; PatchGuard will not modify shared properties automatically")
        fixed_version = min(vulnerability.fixed_versions, key=maven_version_key)
        version_element.text = fixed_version
        try:
            tree.write(pom_path, encoding="utf-8", xml_declaration=True)
        except OSError as exc:
            return PatchRecord(**base, status="needs_manual_review", reason=f"Could not update pom.xml: {exc}")
        return PatchRecord(**base, status="generated", old_version_spec=old_version, new_version_spec=fixed_version)

    async def verify(self, workspace_path: Path) -> tuple[bool, str, str, str]:
        command = maven_command(workspace_path, "--batch-mode", "test")
        try:
            stdout = await run_command(command, workspace_path, 300)
            return True, " ".join(command), stdout, ""
        except ProcessError as exc:
            return False, " ".join(command), exc.stdout, exc.stderr


class MavenAdapterError(RuntimeError):
    pass


def maven_command(repo_path: Path, *arguments: str) -> list[str]:
    """Prefer a committed wrapper so scans are reproducible on Windows and CI."""
    wrapper_cmd = repo_path / "mvnw.cmd"
    if wrapper_cmd.is_file():
        # .cmd files are shell scripts on Windows and cannot be launched directly
        # with asyncio.create_subprocess_exec.
        return ["cmd", "/d", "/s", "/c", " ".join(["mvnw.cmd", *arguments])]
    if (repo_path / "mvnw").is_file():
        return ["mvnw", *arguments]
    return ["mvn", *arguments]


def parse_tgf_tree(text: str, fallback_name: str) -> DependencyGraph:
    """Parse Maven dependency-plugin TGF output into PatchGuard's graph model."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    try:
        separator = lines.index("#")
    except ValueError as exc:
        raise MavenAdapterError("Maven returned an invalid TGF dependency tree") from exc
    raw_nodes: dict[str, tuple[str, str]] = {}
    for line in lines[:separator]:
        node_id, _, coordinate = line.partition(" ")
        name, version = parse_coordinate(coordinate)
        raw_nodes[node_id] = (name, version)
    if not raw_nodes:
        raise MavenAdapterError("Maven resolved no project dependencies")
    raw_edges = [
        (fields[0], fields[1])
        for line in lines[separator + 1 :]
        if len(fields := line.split()) >= 2
    ]
    root_key = next(iter(raw_nodes))
    graph = nx.DiGraph()
    root_name, root_version = raw_nodes[root_key]
    graph.add_node(root_key, name=root_name or fallback_name, version=root_version or "0.0.0", depth=0, paths=[[root_name or fallback_name]])
    for node_key, (name, version) in raw_nodes.items():
        if node_key == root_key:
            continue
        graph.add_node(node_key, name=name, version=version, depth=9999, paths=[])
    for source, target in raw_edges:
        if source in graph and target in graph:
            graph.add_edge(source, target, type="depends_on")
    assign_paths(graph, root_key)
    return DependencyGraph(
        nodes=[GraphNode(id=node_id, name=data["name"], version=data["version"], depth=data["depth"], paths=data["paths"], ecosystem=MAVEN_ECOSYSTEM) for node_id, data in graph.nodes(data=True)],
        edges=[GraphEdge(source=str(source), target=str(target)) for source, target in graph.edges()],
    )


def parse_coordinate(coordinate: str) -> tuple[str, str]:
    # groupId:artifactId:type[:classifier]:version:scope
    parts = coordinate.strip().split(":")
    if len(parts) < 4:
        raise MavenAdapterError(f"Invalid Maven coordinate: {coordinate}")
    name = f"{parts[0]}:{parts[1]}"
    version = parts[-2] if len(parts) >= 5 else parts[-1]
    return name, version


def assign_paths(graph: nx.DiGraph, root_key: str) -> None:
    root_name = graph.nodes[root_key]["name"]
    queue = [(root_key, 0, [root_name])]
    seen: dict[str, int] = {root_key: 0}
    while queue:
        source, depth, path = queue.pop(0)
        for target in graph.successors(source):
            target_path = [*path, graph.nodes[target]["name"]]
            current_depth = seen.get(target)
            if current_depth is None or depth + 1 < current_depth:
                seen[target] = depth + 1
                graph.nodes[target]["depth"] = depth + 1
                graph.nodes[target]["paths"] = [target_path]
                queue.append((target, depth + 1, target_path))
            elif depth + 1 == current_depth and target_path not in graph.nodes[target]["paths"]:
                graph.nodes[target]["paths"].append(target_path)
    for node_key, data in graph.nodes(data=True):
        if node_key != root_key and data["depth"] == 9999:
            data["depth"] = 1
            data["paths"] = [[root_name, data["name"]]]


def local_name(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def child_element(element: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in element if local_name(child) == name), None)


def find_direct_dependency(root: ET.Element, coordinate: str) -> ET.Element | None:
    group_id, artifact_id = coordinate.split(":", 1)
    for child in root:
        if local_name(child) != "dependencies":
            continue
        for dependency in child:
            if local_name(dependency) != "dependency":
                continue
            group = child_element(dependency, "groupId")
            artifact = child_element(dependency, "artifactId")
            if (group.text if group is not None else "") == group_id and (artifact.text if artifact is not None else "") == artifact_id:
                return dependency
    return None


def maven_version_key(version: str) -> tuple[tuple[int, ...], str]:
    numeric, *suffix_parts = re.split(r"[-+]", version, maxsplit=1)
    suffix = suffix_parts[0] if suffix_parts else ""
    return tuple(int(part) if part.isdigit() else 0 for part in numeric.split(".")), suffix
