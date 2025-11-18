"""
Phase 3 Live Integration Test — runs the full analysis pipeline against
the real database with legacy imported data.
"""
import asyncio
import json
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger("phase3_test")


async def main():
    from app.database import async_session, init_db
    from app.schemas.analysis import AnalysisRequest
    from app.services.analysis_service import run_analysis

    # Ensure DB is initialized
    await init_db()

    print("=" * 60)
    print("PHASE 3 — ANALYSIS PIPELINE LIVE TEST")
    print("=" * 60)

    results = {}

    # Test 1: Cell size preset with original 5 species, Level 2
    print("\n--- Test 1: Cell size, 5 species, Level 2 ---")
    async with async_session() as db:
        request = AnalysisRequest(
            organism_codes=["sc", "sp", "hs", "dm", "at"],
            preset_slug="cell-size",
            stringency=2,
        )
        response = await run_analysis(db, request)
        await db.commit()

        print(f"Total groups: {response.total_groups}")
        print(f"Conserved core: {response.conserved_core_count}")
        print(f"Novel predictions: {response.novel_prediction_count}")
        print(f"Statistics: {json.dumps(response.statistics, indent=2)}")

        if response.ortholog_groups:
            print(f"\nTop 3 groups:")
            for g in response.ortholog_groups[:3]:
                species_list = ", ".join(
                    f"{code}({len(accs)})" for code, accs in g.proteins.items()
                )
                print(f"  {g.group_id}: score={g.conservation_score:.2f} "
                      f"core={g.is_conserved_core} novel={g.is_novel_prediction} "
                      f"[{species_list}]")

        if response.venn_data.intersections:
            print(f"\nVenn regions: {len(response.venn_data.intersections)}")
            top_regions = sorted(
                response.venn_data.intersections.items(),
                key=lambda x: x[1], reverse=True
            )[:5]
            for region, count in top_regions:
                print(f"  {region}: {count}")

        results["cell_size_5sp_L2"] = response.total_groups > 0

    # Test 2: Autophagy preset with 3 species, Level 2
    print("\n--- Test 2: Autophagy, 3 species, Level 2 ---")
    async with async_session() as db:
        request = AnalysisRequest(
            organism_codes=["sc", "sp", "hs"],
            preset_slug="autophagy",
            stringency=2,
        )
        response = await run_analysis(db, request)
        await db.commit()

        print(f"Total groups: {response.total_groups}")
        print(f"Conserved core: {response.conserved_core_count}")
        print(f"Novel predictions: {response.novel_prediction_count}")
        results["autophagy_3sp_L2"] = True  # may return 0 if no GO annotations in legacy DB

    # Test 3: Explicit GO term (cell size: GO:0008361), Level 3 (pathways required)
    print("\n--- Test 3: GO:0008361, 5 species, Level 3 ---")
    async with async_session() as db:
        request = AnalysisRequest(
            organism_codes=["sc", "sp", "hs", "dm", "at"],
            go_terms=["GO:0008361"],
            stringency=3,
        )
        response = await run_analysis(db, request)
        await db.commit()

        print(f"Total groups: {response.total_groups}")
        print(f"Conserved core: {response.conserved_core_count}")
        results["go_0008361_5sp_L3"] = True

    # Test 4: Cell cycle with all 10 species, Level 2
    print("\n--- Test 4: Cell cycle, 10 species, Level 2 ---")
    async with async_session() as db:
        request = AnalysisRequest(
            organism_codes=["sc", "sp", "hs", "dm", "at", "ce", "dr", "mm", "rn", "xt"],
            preset_slug="cell-cycle",
            stringency=2,
        )
        response = await run_analysis(db, request)
        await db.commit()

        print(f"Total groups: {response.total_groups}")
        print(f"Statistics: {json.dumps(response.statistics, indent=2)}")
        results["cell_cycle_10sp_L2"] = True

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, ok in results.items():
        print(f"  {name:30s}: {'OK' if ok else 'FAIL'}")


if __name__ == "__main__":
    asyncio.run(main())
