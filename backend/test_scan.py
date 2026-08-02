import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.config import get_settings
from app.services.repository import clone_repository
from app.services.graph_engine import build_dependency_graph

async def main():
    settings = get_settings()
    repo_path = r"C:\Users\niteen singh\Downloads\PatchGuard_combined\PatchGuard\demo-repo"
    
    print(f"Testing scan of: {repo_path}")
    print(f"Local repos allowed: {settings.patchguard_allow_local_repos}")
    
    try:
        print("\n1. Cloning/copying repository...")
        scan_id, clone_path = await clone_repository(repo_path, settings)
        print(f"   ✓ Scan ID: {scan_id}")
        print(f"   ✓ Clone path: {clone_path}")
        
        print("\n2. Building dependency graph...")
        graph, ecosystem = await build_dependency_graph(clone_path)
        print(f"   ✓ Ecosystem: {ecosystem}")
        print(f"   ✓ Nodes: {len(graph.nodes)}")
        print(f"   ✓ Edges: {len(graph.edges)}")
        
        print("\n✅ Scan completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
