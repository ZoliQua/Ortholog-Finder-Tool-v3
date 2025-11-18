import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.services.analysis_service import run_analysis

router = APIRouter()


@router.post("/run", response_model=AnalysisResponse)
async def run_analysis_endpoint(
    request: AnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run the ortholog finder analysis pipeline."""
    return await run_analysis(db, request)


@router.post("/export")
async def export_analysis(
    request: AnalysisRequest,
    fmt: str = Query(default="csv", enum=["csv", "tsv"]),
    db: AsyncSession = Depends(get_db),
):
    """Run analysis and return results as CSV or TSV download."""
    response = await run_analysis(db, request)

    delimiter = "\t" if fmt == "tsv" else ","
    output = io.StringIO()
    writer = csv.writer(output, delimiter=delimiter)

    # Collect all species codes from the results
    species_codes = sorted(response.venn_data.species_labels.keys())

    # Header
    header = [
        "group_id",
        "source",
        "conservation_score",
        "is_conserved_core",
        "is_novel_prediction",
        "predicted_species",
    ]
    for code in species_codes:
        header.append(f"proteins_{code.upper()}")
    header.append("pathway_count")
    writer.writerow(header)

    # Rows
    for group in response.ortholog_groups:
        row = [
            group.group_id,
            group.source,
            f"{group.conservation_score:.3f}",
            str(group.is_conserved_core),
            str(group.is_novel_prediction),
            ";".join(group.predicted_species) if group.predicted_species else "",
        ]
        for code in species_codes:
            proteins = group.proteins.get(code, [])
            row.append(";".join(proteins) if proteins else "")

        pw_count = 0
        if group.pathway_annotations:
            pw_count = sum(len(v) for v in group.pathway_annotations.values())
        row.append(str(pw_count))

        writer.writerow(row)

    content = output.getvalue()
    media_type = "text/tab-separated-values" if fmt == "tsv" else "text/csv"
    filename = f"ortholog_results.{fmt}"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
