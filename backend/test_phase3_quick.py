"""Quick Phase 3 test — single small query to validate pipeline."""
import asyncio
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


async def main():
    from app.database import async_session, init_db
    from app.schemas.analysis import AnalysisRequest
    from app.services.analysis_service import run_analysis

    await init_db()

    print("=" * 60)
    print("PHASE 3 — QUICK PIPELINE TEST")
    print("=" * 60)

    # Small query: cell size, 3 species, Level 2
    async with async_session() as db:
        request = AnalysisRequest(
            organism_codes=["sc", "sp", "hs"],
            go_terms=["GO:0008361"],  # cell size regulation
            stringency=2,
            hit_threshold=1,
        )
        response = await run_analysis(db, request)
        await db.commit()

    print(f"\nQuery: GO:0008361 (cell size), species=[sc, sp, hs], Level 2")
    print(f"Total groups: {response.total_groups}")
    print(f"Conserved core: {response.conserved_core_count}")
    print(f"Novel predictions: {response.novel_prediction_count}")
    print(f"Statistics: {json.dumps(response.statistics, indent=2)}")

    if response.venn_data.intersections:
        print(f"\nVenn regions ({len(response.venn_data.intersections)}):")
        for region, count in sorted(response.venn_data.intersections.items()):
            print(f"  {region}: {count} groups")

    if response.ortholog_groups:
        print(f"\nTop 5 groups:")
        for g in response.ortholog_groups[:5]:
            species = ", ".join(f"{c}({len(a)})" for c, a in g.proteins.items())
            pw = ""
            if g.pathway_annotations:
                pw_count = sum(len(v) for v in g.pathway_annotations.values())
                pw = f" pw={pw_count}"
            print(f"  {g.group_id}: score={g.conservation_score:.2f} "
                  f"core={g.is_conserved_core} novel={g.is_novel_prediction}"
                  f"{pw} [{species}]")

    print(f"\nPipeline: {'OK' if response.total_groups > 0 else 'NO RESULTS'}")


if __name__ == "__main__":
    asyncio.run(main())
