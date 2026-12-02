"""Bind the verified two-round width matrix to the benchmark's retained first draw."""
import json

from import_width_matrix import ARMS, no_duplicate_keys, render, require, verify


FIELDS = ("n", "correct", "total_tokens", "baseline_correct", "baseline_tokens")


def paired_counts(row):
    return {k: row[k] for k in FIELDS}


def device_counts(strata, row, name):
    allowed = {"same_gpu", "other_gpu_same_host"}
    require(isinstance(strata, dict) and bool(strata) and set(strata) <= allowed,
            f"{name}: expected per-device paired counts")
    checked = {}
    for group, entry in strata.items():
        require(isinstance(entry, dict) and all(type(entry.get(k)) is int for k in FIELDS),
                f"{name}/{group}: missing integer counts")
        values = paired_counts(entry)
        n = values["n"]
        require(n >= 0 and all(0 <= values[k] <= n for k in ("correct", "baseline_correct"))
                and all(int(n > 0) <= values[k] <= 32768*n for k in ("total_tokens", "baseline_tokens")),
                f"{name}/{group}: impossible device counts")
        if n:
            checked[group] = values
    require(all(sum(g[k] for g in checked.values()) == row[k] for k in FIELDS),
            f"{name}: strata do not sum to the paired round")
    return checked


def collect_matrix(path, legacy, draws):
    data = json.loads(path.read_text(), object_pairs_hook=no_duplicate_keys)
    ranking = verify(data)
    winner = f"D{data['winner']}"
    calibration = json.loads((path.parent / "selected-width.json").read_bytes())
    repeats = json.loads((path.parent / "d4-three-cell-replication.json").read_bytes())["cells"]
    selected, first, selected_draws, devices = {}, {}, {}, {}
    for cell, item in data["cells"].items():
        rounds = item["rounds"]
        base = draws[cell]["comparator_B"]
        b1 = rounds[winner][0]
        require((b1["n"], b1["baseline_correct"], b1["baseline_tokens"])
                == (base["n"], base["correct"], base["total_tokens"]),
                f"{cell}: R1 baseline differs from the comparators' retained benchmark draw")
        for arm in ARMS:
            old = (calibration["cells"][cell] if arm == "D4"
                   else calibration["widths"].get(f"{cell}.{arm}"))
            if old is not None:
                require(paired_counts(rounds[arm][0]) == paired_counts(old),
                        f"{cell}/{arm}: retained first round changed")
        if cell in repeats:
            require(paired_counts(rounds["D4"][1]) == paired_counts(repeats[cell]["round2"]),
                    f"{cell}: retained second D4 round changed")

        chosen = item["selected_round"][winner]
        winner_pair = rounds[winner]
        strata = item.get("device_rounds", {}).get(winner)
        require(isinstance(strata, list) and len(strata) == 2,
                f"{cell}/{winner}: need device strata for both rounds")
        verified = [device_counts(st, row, f"{cell}/{winner}/R{j}")
                    for j, (st, row) in enumerate(zip(strata, winner_pair), 1)]
        devices[cell] = verified[chosen-1]
        comparators = {k: v for k, v in legacy[cell].items() if k != "D4"}
        first[cell] = {winner: paired_counts(b1), **comparators}
        selected[cell] = {winner: paired_counts(winner_pair[chosen-1]), **comparators}
        selected_draws[cell] = dict(selected_round=chosen, comparator_round=1, comparator_B=base,
                                    paired_B_by_round=[dict(n=r["n"], correct=r["baseline_correct"],
                                                            total_tokens=r["baseline_tokens"])
                                                       for r in winner_pair])
    return winner, selected, first, selected_draws, devices, render(data, ranking)
