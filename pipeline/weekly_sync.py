#!/usr/bin/env python3
"""Incremental entry point sharing the historical planner and publication guard."""
import learn


def run_weekly_sync(*, repo, knowledge_dir=None, config_dir=None, min_delta_to_resynth=5,
                    min_evidence=2, execute=False, apply_prune=False, runner=None, model=None, **kwargs):
    if apply_prune:
        raise ValueError("Automatic retirement is disabled. Review stale entries with clean.py first.")
    return learn.run(mode="incremental", repo=repo, knowledge_dir=knowledge_dir, config_dir=config_dir,
                     min_delta=min_delta_to_resynth, min_evidence=min_evidence, execute=execute,
                     runner=runner, model=model, **kwargs)


def main(argv=None):
    return learn.main(argv, default_mode="incremental")


if __name__ == "__main__":
    raise SystemExit(main())
