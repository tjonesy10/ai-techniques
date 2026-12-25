"""Local-only crash consistency demonstrator; never contacts a real service."""
import argparse
import os
import sqlite3
from pathlib import Path

POLICIES = {
    "volatile": (False, False),
    "checkpoint": (True, False),
    "keyed_replay": (False, True),
    "keyed_checkpoint": (True, True),
}

def abort_if(fault, step, phase):
    if fault == (step, phase):
        os._exit(97)

def perform(destination, step, payload, keyed):
    # One transaction on the cooperating destination, independent of checkpoint.
    with sqlite3.connect(destination) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS effects (step INTEGER, payload TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS calls (step INTEGER)")
        db.execute("INSERT INTO calls VALUES (?)", (step,))
        prior = db.execute("SELECT payload FROM effects WHERE step=?", (step,)).fetchall()
        if keyed and prior:
            if prior != [(payload,)]:
                raise ValueError("conflicting receipt")
        else:
            db.execute("INSERT INTO effects VALUES (?, ?)", (step, payload))

def run(folder, policy, steps, fault=None):
    checkpoint, keyed = POLICIES[policy]
    folder = Path(folder)
    with sqlite3.connect(folder / "checkpoint.sqlite") as state:
        state.execute("CREATE TABLE IF NOT EXISTS progress (id INTEGER PRIMARY KEY CHECK(id=1), next_step INTEGER)")
        state.execute("INSERT OR IGNORE INTO progress VALUES (1,0)")
        state.commit()
        start = state.execute("SELECT next_step FROM progress WHERE id=1").fetchone()[0] if checkpoint else 0
        for step in range(start, len(steps)):
            abort_if(fault, step, "before_effect")
            perform(folder / "destination.sqlite", step, steps[step], keyed)
            abort_if(fault, step, "after_effect")
            if checkpoint:
                state.execute("UPDATE progress SET next_step=? WHERE id=1", (step + 1,))
                state.commit()
            abort_if(fault, step, "after_checkpoint")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("policy", choices=POLICIES)
    p.add_argument("--steps", nargs="+", required=True)
    p.add_argument("--fault-step", type=int)
    p.add_argument("--fault-phase", choices=["before_effect", "after_effect", "after_checkpoint"])
    args = p.parse_args()
    if (args.fault_step is None) != (args.fault_phase is None):
        p.error("fault step and phase must be supplied together")
    fault = (args.fault_step, args.fault_phase) if args.fault_step is not None else None
    run(args.folder, args.policy, args.steps, fault)
