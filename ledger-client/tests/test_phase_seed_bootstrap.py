from pathlib import Path

from app.services.seed_bootstrap_service import SeedBootstrapService


def test_seed_bootstrap_loads_nodes_and_packets():
    svc = SeedBootstrapService(Path('seeds'))
    assert svc.load_node_summaries()
    assert svc.load_packet_summaries()
