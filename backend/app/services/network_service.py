"""
Network construction service.

Builds PPI network data from STRING interactions + ortholog edges.
Used for Cytoscape.js visualization on the frontend.
"""

import logging
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.string_client import string_client

logger = logging.getLogger(__name__)


async def build_network_for_groups(
    db: AsyncSession,
    groups: list[dict],
    organism_map: dict,
    max_proteins_per_species: int = 50,
) -> dict:
    """
    Build a PPI network for proteins in the ortholog groups.

    Queries STRING for interactions within each species, then adds
    ortholog edges between species.

    Args:
        groups: ortholog groups with proteins per species
        organism_map: {code: Organism}
        max_proteins_per_species: limit to avoid massive STRING queries

    Returns: {
        "nodes": [{id, label, species, species_code}],
        "edges": [{source, target, type, score}],
        "species_networks": {code: {interactions: [...]}},
    }
    """
    # Collect proteins per species
    proteins_by_species: dict[str, set[str]] = defaultdict(set)
    for group in groups:
        for code, accessions in group.get("proteins", {}).items():
            proteins_by_species[code].update(accessions)

    nodes = []
    edges = []
    species_networks: dict[str, dict] = {}

    # Build nodes
    node_ids: set[str] = set()
    for code, accessions in proteins_by_species.items():
        org = organism_map.get(code)
        org_name = org.name_short if org else code
        for acc in list(accessions)[:max_proteins_per_species]:
            node_id = f"{code}:{acc}"
            if node_id not in node_ids:
                node_ids.add(node_id)
                nodes.append({
                    "id": node_id,
                    "label": acc,
                    "species": org_name,
                    "species_code": code,
                })

    # Add ortholog edges between species
    for group in groups:
        proteins = group.get("proteins", {})
        species_with_proteins = [
            (code, accs) for code, accs in proteins.items()
            if accs and code in organism_map
        ]

        # Connect representative proteins across species
        for i in range(len(species_with_proteins)):
            for j in range(i + 1, len(species_with_proteins)):
                code_a, accs_a = species_with_proteins[i]
                code_b, accs_b = species_with_proteins[j]

                source_id = f"{code_a}:{accs_a[0]}"
                target_id = f"{code_b}:{accs_b[0]}"

                if source_id in node_ids and target_id in node_ids:
                    edges.append({
                        "source": source_id,
                        "target": target_id,
                        "type": "ortholog",
                        "score": 1.0,
                        "group_id": group.get("group_id"),
                    })

    # Query STRING for within-species PPI interactions
    for code, accessions in proteins_by_species.items():
        org = organism_map.get(code)
        if not org:
            continue

        acc_list = list(accessions)[:max_proteins_per_species]
        if len(acc_list) < 2:
            continue

        try:
            interactions = await string_client.get_interactions(
                db,
                identifiers=acc_list,
                species_taxid=org.taxonomy_id,
                required_score=400,
            )

            species_networks[code] = {
                "interaction_count": len(interactions),
                "interactions": interactions[:100],  # cap for response size
            }

            # Add STRING edges
            for interaction in interactions[:100]:
                pa = interaction.get("protein_a", "")
                pb = interaction.get("protein_b", "")
                source_id = f"{code}:{pa}"
                target_id = f"{code}:{pb}"

                # STRING returns gene names, need to match to our node IDs
                # Try matching by protein name
                if source_id in node_ids and target_id in node_ids:
                    edges.append({
                        "source": source_id,
                        "target": target_id,
                        "type": "ppi",
                        "score": interaction.get("combined_score", 0),
                        "source_db": "STRING",
                    })

        except Exception as e:
            logger.warning(f"STRING query failed for {code}: {e}")

    logger.info(f"Network: {len(nodes)} nodes, {len(edges)} edges")

    return {
        "nodes": nodes,
        "edges": edges,
        "species_networks": species_networks,
    }
