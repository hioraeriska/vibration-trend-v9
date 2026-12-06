# Vibration trend classification.
# One series in, one label plus onset time out. Standard library only.

import json
import math
import os

MIN_RUN = 6
MERGE_GAP = 5
GATE_LIFT = 0.14
FLOOR_GAP = 1.6
PEAK_NEED = 0.9
DENSITY_NEED = 0.7
LEVEL_JUMP = 0.5
TAIL_LIFT = 0.7
SPIKE_MARGIN = 0.26
MIN_AFTER = 7
MIN_SPAN_AFTER = 14
MIN_BEFORE = 6
MIN_SPAN_BEFORE = 10


def median(values):
    ordered = sorted(values)
    count = len(ordered)
    half = count // 2
    if count % 2:
        return ordered[half]
    return (ordered[half - 1] + ordered[half]) / 2


def runs_above(series, gate, start, stop, minimum):
    found = []
    i = start
    while i < stop:
        if series[i] > gate:
            j = i
            while j < stop and series[j] > gate:
                j = j + 1
            if j - i >= minimum:
                found.append((i, j))
            i = j
        else:
            i = i + 1
    return found


def excursions_above(logs, gate, count):
    raw = runs_above(logs, gate, 0, count, 1)
    groups = []
    for run in raw:
        if groups and run[0] - groups[-1][1] < MERGE_GAP:
            groups[-1][1] = run[1]
            groups[-1][2].append(run)
        else:
            groups.append([run[0], run[1], [run]])
    return groups


def pick_onset(logs, smooth, group, gate, base, count):
    solid = [run for run in group[2] if run[1] - run[0] >= MIN_RUN]
    if not solid:
        return None
    k = group[1]
    while k < count and logs[k] <= gate:
        k = k + 1
    returning = group[1] < count and k - group[1] >= MERGE_GAP
    peak = max(logs[group[0]:group[1]]) - base
    above = sum(1 for j in range(group[0], group[1]) if logs[j] > gate)
    density = above / max(1, group[1] - group[0])
    if not (peak > PEAK_NEED or (not returning and density >= DENSITY_NEED)):
        return None
    if returning:
        return solid[0][0]
    smoothed = runs_above(smooth, gate, group[0], group[1], MIN_RUN)
    first = smoothed[0] if smoothed else solid[0]
    last = solid[-1]
    jump = median(logs[last[0]:last[1]]) - median(logs[first[0]:first[0] + MIN_RUN])
    if jump > LEVEL_JUMP:
        return last[0]
    return first[0]


def shape_at(times, smooth, base, onset, count):
    tail = median(smooth[-5:])
    peak = max(smooth[onset:])
    mid = (base + tail) / 2
    cross = -1
    for i in range(onset, count):
        if smooth[i] > mid:
            cross = i
            break
    high = sum(1 for j in range(onset, count) if smooth[j] > tail + SPIKE_MARGIN)
    if tail - base < 0.15:
        label = "spike_recovery" if peak - base > PEAK_NEED and high >= 5 else "no_change"
        return label, times[onset]
    if high >= 5 and tail - base < 0.5:
        return "spike_recovery", times[onset]
    if cross >= 0 and cross - onset > 5:
        return "sustained_rise", times[onset]
    return "step_stable", times[onset]


def scan(times, logs, smooth, count, base, gate):
    outcome = None
    for group in excursions_above(logs, gate, count):
        onset = pick_onset(logs, smooth, group, gate, base, count)
        if onset is not None:
            if (
                count - onset >= MIN_AFTER
                and times[-1] - times[onset] >= MIN_SPAN_AFTER
                and onset >= MIN_BEFORE
                and times[onset] - times[0] >= MIN_SPAN_BEFORE
            ):
                return shape_at(times, smooth, base, onset, count)
            if count - onset <= MIN_AFTER and count >= 3 and median(smooth[-3:]) - base > TAIL_LIFT:
                return "insufficient_data", None
            return "no_change", None
    return outcome


def classify(times, values):
    count = len(values)
    logs = [math.log(x) for x in values]
    ordered = sorted(logs)
    widest = 0.0
    cut = -1
    for i in range(min(count // 2, count - 1)):
        gap = ordered[i + 1] - ordered[i]
        if gap > widest:
            widest, cut = gap, i
    if widest > FLOOR_GAP and cut >= 0:
        floor = ordered[cut]
        keep = [j for j in range(count) if logs[j] > floor]
        times = [times[j] for j in keep]
        values = [values[j] for j in keep]
        logs = [logs[j] for j in keep]
        count = len(values)
    smooth = []
    for i in range(count):
        if i == 0:
            smooth.append(median(logs[:3]))
        elif i == count - 1:
            smooth.append(median(logs[-3:]))
        else:
            smooth.append(median(logs[i - 1:i + 2]))
    if count < 15 or times[-1] - times[0] < 14:
        return "insufficient_data", None
    quarter = max(1, count // 4)
    overall = median(values)
    head = sorted(smooth[j] for j in range(quarter) if values[j] >= overall / 3)
    if len(head) < 5:
        head = sorted(smooth[:quarter])
    med = median(head)
    low = head[len(head) // 4]
    found = scan(times, logs, smooth, count, med, med + GATE_LIFT)
    if found is None:
        found = scan(times, logs, smooth, count, low, low + GATE_LIFT)
    if found:
        return found
    if count >= 3 and median(smooth[-3:]) - med > TAIL_LIFT:
        return "insufficient_data", None
    return "no_change", None


def verify_written(path, label, onset):
    with open(path) as handle:
        saved = json.load(handle)
    if saved["label"] != label or saved["onset_time"] != onset:
        raise ValueError(f"output mismatch in {path}: {saved}")
    return path


def run():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name)) as handle:
        payload = json.load(handle)
    label, onset = classify(payload["timestamps"], payload["values"])
    result = {"label": label, "onset_time": onset}
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "w") as handle:
        handle.write(json.dumps(result))
    checked = verify_written(out_path, label, onset)
    print(f"wrote {checked}: {label} @ {onset}")


if __name__ == "__main__":
    run()
