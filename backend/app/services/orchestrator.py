"""
Orchestrator Service - Coordinates the multi-agent pipeline
"""
import asyncio
import pandas as pd
from typing import Dict
from datetime import datetime
from bson import ObjectId

from app.database.mongodb import get_db
from app.services.agents.cleaner_agent import CleanerAgent
from app.services.agents.eda_agent import EDAAgent
from app.services.agents.insight_agent import InsightAgent
from app.services.agents.visualization_agent import VisualizationAgent

# Map of dataset_id -> asyncio.Queue for SSE log streaming
log_queue: Dict[str, asyncio.Queue] = {}


async def send_log(dataset_id: str, message: str):
    """Push a log message to the SSE queue if a consumer is listening."""
    if dataset_id in log_queue:
        await log_queue[dataset_id].put(message)
    print(f"[PIPELINE] {message}")


async def run_pipeline(dataset_id: str, file_path: str, analysis_id: str):
    """Main pipeline: runs all agents sequentially and saves results to MongoDB."""
    db = get_db()

    async def update_status(status: str, extra: dict = {}):
        await db["analyses"].update_one(
            {"_id": ObjectId(analysis_id)},
            {"$set": {"status": status, **extra}},
        )

    try:
        await send_log(dataset_id, "[Orchestrator] Pipeline started.")

        # Load dataset from disk
        df = pd.read_csv(file_path)
        await send_log(dataset_id, f"[Orchestrator] Dataset loaded: {df.shape[0]} rows × {df.shape[1]} cols.")

        # --- Agent 1: Cleaner ---
        await send_log(dataset_id, "[Cleaner] Starting data cleaning...")
        cleaner = CleanerAgent()
        cleaned_df, cleaning_summary = cleaner.run(df)
        await send_log(dataset_id, f"[Cleaner] Removed {cleaning_summary['duplicates_removed']} duplicates, filled {sum(cleaning_summary['missing_values_filled'].values())} missing values, clipped {cleaning_summary['outliers_handled']} outliers.")

        await update_status("cleaning", {"cleaning_summary": cleaning_summary})
        await send_log(dataset_id, "[Cleaner] ✅ Done.")

        # --- Agent 2: EDA ---
        await send_log(dataset_id, "[EDA] Computing exploratory data analysis...")
        eda_agent = EDAAgent()
        eda_results = eda_agent.run(cleaned_df)
        await send_log(dataset_id, f"[EDA] Summary stats computed for {len(eda_results.get('summary_stats', {}))} columns.")
        await send_log(dataset_id, "[EDA] Correlation matrix built.")
        await send_log(dataset_id, "[EDA] ✅ Done.")

        await update_status("analyzing", {"eda_results": eda_results})

        # --- Agent 3: Insight Generator ---
        await send_log(dataset_id, "[Insight] Generating AI insights from EDA results...")
        insight_agent = InsightAgent()
        insights = insight_agent.run(eda_results)
        await send_log(dataset_id, f"[Insight] Generated {len(insights)} insights.")
        await send_log(dataset_id, "[Insight] ✅ Done.")

        await update_status("generating_insights", {"insights": insights})

        # --- Agent 4: Visualization ---
        await send_log(dataset_id, "[Visualization] Generating Plotly charts...")
        viz_agent = VisualizationAgent()
        charts = viz_agent.run(cleaned_df)
        await send_log(dataset_id, f"[Visualization] {len(charts)} charts generated.")
        await send_log(dataset_id, "[Visualization] ✅ Done.")

        # Save final results
        await update_status("completed", {
            "eda_results": eda_results,
            "insights": insights,
            "charts": charts,
            "completed_at": datetime.utcnow(),
        })

        await send_log(dataset_id, "[Orchestrator] 🎉 All agents completed. Results saved.")
        if dataset_id in log_queue:
            await log_queue[dataset_id].put("__DONE__")

    except Exception as e:
        error_msg = f"[Orchestrator] ❌ Pipeline failed: {str(e)}"
        await send_log(dataset_id, error_msg)
        await update_status("failed", {"error": str(e)})
        if dataset_id in log_queue:
            await log_queue[dataset_id].put("__ERROR__")
