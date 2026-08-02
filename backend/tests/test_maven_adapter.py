import tempfile
import unittest
from pathlib import Path

from app.models import GraphNode, VulnerabilityRecord
from app.services.maven_adapter import MavenAdapter, parse_tgf_tree


TGF = """1 com.example:demo:jar:1.0.0:compile
2 org.apache.commons:commons-text:jar:1.9:compile
3 org.apache.commons:commons-lang3:jar:3.12.0:compile
#
1 2 compile
2 3 compile
"""


class MavenAdapterTests(unittest.TestCase):
    def test_tgf_tree_preserves_maven_coordinates_and_depth(self) -> None:
        graph = parse_tgf_tree(TGF, "demo")
        nodes = {node.name: node for node in graph.nodes}

        self.assertEqual(nodes["org.apache.commons:commons-text"].version, "1.9")
        self.assertEqual(nodes["org.apache.commons:commons-text"].depth, 1)
        self.assertEqual(nodes["org.apache.commons:commons-lang3"].depth, 2)
        self.assertEqual(nodes["org.apache.commons:commons-lang3"].ecosystem, "Maven")

    def test_direct_dependency_version_is_updated_without_touching_other_elements(self) -> None:
        pom = """<project xmlns=\"http://maven.apache.org/POM/4.0.0\"><modelVersion>4.0.0</modelVersion><dependencies><dependency><groupId>org.apache.commons</groupId><artifactId>commons-text</artifactId><version>1.9</version></dependency></dependencies></project>"""
        vulnerability = VulnerabilityRecord(
            id="GHSA-test",
            package="org.apache.commons:commons-text",
            version="1.9",
            summary="test",
            severity="high",
            node_id="2",
            depth=1,
            paths=[["demo", "org.apache.commons:commons-text"]],
            fixed_versions=["1.10.0"],
        )
        node = GraphNode(id="2", name=vulnerability.package, version="1.9", depth=1, paths=vulnerability.paths, ecosystem="Maven")
        with tempfile.TemporaryDirectory() as directory:
            pom_path = Path(directory) / "pom.xml"
            pom_path.write_text(pom, encoding="utf-8")
            patch = MavenAdapter().generate_patch("scan", vulnerability.id, node, vulnerability, Path(directory))

            self.assertEqual(patch.status, "generated")
            self.assertEqual(patch.old_version_spec, "1.9")
            self.assertEqual(patch.new_version_spec, "1.10.0")
            self.assertIn("1.10.0", pom_path.read_text(encoding="utf-8"))

    def test_property_controlled_version_requires_review(self) -> None:
        pom = """<project><dependencies><dependency><groupId>org.apache.commons</groupId><artifactId>commons-text</artifactId><version>${commons.text.version}</version></dependency></dependencies></project>"""
        vulnerability = VulnerabilityRecord(
            id="GHSA-test",
            package="org.apache.commons:commons-text",
            version="1.9",
            summary="test",
            severity="high",
            node_id="2",
            depth=1,
            paths=[["demo", "org.apache.commons:commons-text"]],
            fixed_versions=["1.10.0"],
        )
        node = GraphNode(id="2", name=vulnerability.package, version="1.9", depth=1, paths=vulnerability.paths, ecosystem="Maven")
        with tempfile.TemporaryDirectory() as directory:
            pom_path = Path(directory) / "pom.xml"
            pom_path.write_text(pom, encoding="utf-8")
            patch = MavenAdapter().generate_patch("scan", vulnerability.id, node, vulnerability, Path(directory))

            self.assertEqual(patch.status, "needs_manual_review")
            self.assertIn("property", patch.reason or "")


if __name__ == "__main__":
    unittest.main()
