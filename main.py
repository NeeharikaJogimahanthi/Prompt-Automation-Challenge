"""Command-line entrypoint for the Prompt Automation Evaluation Suite."""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import sys
from pathlib import Path
from typing import Sequence

from src.config import RuntimeConfig, load_runtime_config
from src.exceptions import PipelineError
from src.llm import probe_model_availability
from src.orchestrator import execute_pipeline
from src.security import format_safe_error
from src.utils.logger import setup_app_logger


def create_cli_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="prompt-automation-suite",
        description=(
            "Structured LangChain LCEL & Google Gemini automation runner with Pydantic v2 "
            "validation, concurrent execution, TTL caching, and input/output security gates."
        ),
    )
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--all",
        action="store_true",
        help="Run all three evaluation tasks (1: E-Commerce, 2: Medical, 3: Quantum vs AI).",
    )
    mode_group.add_argument(
        "--task",
        type=int,
        choices=[1, 2, 3],
        help="Run a single task by number (1, 2, or 3).",
    )
    mode_group.add_argument(
        "--check-model",
        action="store_true",
        help="Verify live Gemini API access to the configured GEMINI_MODEL.",
    )

    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use deterministic offline mock responses (never triggered automatically on API errors).",
    )
    parser.add_argument(
        "--context",
        type=str,
        default=None,
        help="Optional supplemental user context (screened by security validation).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Target directory for Markdown and JSON reports (default: reports/).",
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Execute tasks sequentially rather than concurrently.",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass the in-memory LRU/TTL response cache for this invocation.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Override sampling temperature [0.0, 2.0] for this run.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Override concurrent worker pool size [1, 8] for this run.",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Enable cProfile around execution and print top cumulative hotspots.",
    )
    return parser


def _render_console_summary(outcome) -> None:
    """Print execution telemetry and generated artifact paths."""
    print("\n=== Prompt Automation Suite Execution Summary ===")
    if outcome.telemetry_report:
        report = outcome.telemetry_report
        print(f"Execution ID  : {report.execution_id}")
        print(f"Strategy      : {report.strategy}")
        print(f"Cache Hits    : {report.cache_hits}")
        print(f"Total Elapsed : {report.elapsed_ms:.2f} ms")
        print("-" * 96)
        print(
            f"{'Task':<24} {'Mode':<6} {'API Status':<16} {'Validation':<11} "
            f"{'Cache':<6} {'Retries':<8} {'Elapsed(ms)':<12}"
        )
        print("-" * 96)
        for item in report.tasks:
            cache_tag = "HIT" if item.cache_hit else "MISS"
            print(
                f"{f'{item.task_id}: {item.task_slug}':<24} {item.mode:<6} "
                f"{item.api_status:<16} {item.validation_status:<11} "
                f"{cache_tag:<6} {item.retries:<8} {item.duration_ms:<12.2f}"
            )
        print("-" * 96)

    if outcome.artifact_paths:
        print("Generated Artifacts:")
        for artifact in outcome.artifact_paths:
            print(f"  - {artifact}")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning POSIX status code (0 on success, non-zero on error)."""
    parser = create_cli_parser()
    parsed = parser.parse_args(argv)

    try:
        config = load_runtime_config(output_dir_override=parsed.output_dir)
        overrides: dict[str, object] = {}
        if parsed.no_cache:
            overrides["cache_enabled"] = False
        if parsed.sequential:
            overrides["concurrent_mode"] = False
        if parsed.temperature is not None:
            overrides["sampling_temp"] = parsed.temperature
        if parsed.workers is not None:
            overrides["worker_pool_size"] = parsed.workers
        if overrides:
            config = RuntimeConfig.model_validate({**config.__dict__, **overrides})
    except (PipelineError, ValueError) as exc:
        print(f"[CONFIGURATION ERROR] {format_safe_error(exc)}", file=sys.stderr)
        return 2

    setup_app_logger(config.verbosity)

    if parsed.check_model:
        try:
            is_ready, model_list = probe_model_availability(config)
            print(f"Configured GEMINI_MODEL: {config.model_id}")
            print(f"Accessible to account  : {is_ready}")
            print(f"Total models returned  : {len(model_list)}")
            if not is_ready:
                preview = ", ".join(model_list[:10])
                print(
                    f"Model '{config.model_id}' was not listed in account models. "
                    f"Sample available models: {preview}",
                    file=sys.stderr,
                )
                return 3
            return 0
        except PipelineError as exc:
            print(f"[MODEL CHECK FAILED] {format_safe_error(exc)}", file=sys.stderr)
            return 1

    selected_tasks = [1, 2, 3] if parsed.all else [parsed.task]
    profiler = cProfile.Profile() if parsed.profile else None

    try:
        if profiler is not None:
            profiler.enable()
        outcome = execute_pipeline(
            config,
            task_ids=selected_tasks,
            offline_mock=parsed.mock,
            supplemental_context=parsed.context,
            concurrent=not parsed.sequential,
        )
    except PipelineError as exc:
        print(f"\n[EXECUTION FAILED] {format_safe_error(exc)}", file=sys.stderr)
        return 1
    finally:
        if profiler is not None:
            profiler.disable()

    _render_console_summary(outcome)

    if profiler is not None:
        stream = io.StringIO()
        prof_stats = pstats.Stats(profiler, stream=stream).sort_stats("cumulative")
        prof_stats.print_stats(12)
        print("\n=== Profiler Top Hotspots (cumulative) ===")
        print(stream.getvalue())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
