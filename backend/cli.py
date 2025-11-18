"""CLI commands for the Ortholog Finder Tool backend."""

import asyncio
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


async def cmd_import():
    """Run the legacy data import."""
    from app.database import async_session, init_db
    from app.legacy.importer import run_full_import

    await init_db()

    async with async_session() as session:
        stats = await run_full_import(session)

    print("\nImport summary:")
    for key, value in stats.items():
        print(f"  {key}: {value:,}")


async def cmd_seed():
    """Seed only organisms and presets (no legacy data)."""
    from app.database import async_session, init_db
    from app.legacy.importer import seed_organisms, seed_presets

    await init_db()

    async with async_session() as session:
        organisms = await seed_organisms(session)
        await seed_presets(session)
        await session.commit()

    print(f"Seeded {len(organisms)} organisms and presets")


async def cmd_server():
    """Start the development server."""
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


COMMANDS = {
    "import": cmd_import,
    "seed": cmd_seed,
    "server": cmd_server,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(f"Usage: python cli.py [{' | '.join(COMMANDS.keys())}]")
        sys.exit(1)

    asyncio.run(COMMANDS[sys.argv[1]]())
