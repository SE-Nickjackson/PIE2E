"""Read the released 33-bus sample and summarize its five-minute profiles."""

import argparse
import csv
import math
from pathlib import Path
from typing import NamedTuple


OUTPUT = Path(__file__).resolve().parent / "Private_Dataset" / "case33_dataset.csv"
DAYS = 10
STEP_MINUTES = 5
STEPS_PER_DAY = 24 * 60 // STEP_MINUTES
PV_BUSES = (7, 10, 18, 24, 27)
PV_KWP = (600, 1400, 600, 1000, 1400)
SHARES = tuple(rating / sum(PV_KWP) for rating in PV_KWP)
# For this case study, the Table II ratings also set the active-power ceilings.
PV_LIMITS_MW = tuple(rating / 1000 for rating in PV_KWP)
PV_TOTAL_MW = sum(PV_KWP) / 1000
HOURLY = (
    1.05, 1.05, 1.05, 1.05, 1.05, 1.10, 1.20, 1.30, 1.40, 1.50, 1.50, 1.45,
    1.40, 1.50, 1.55, 1.60, 1.60, 1.50, 1.40, 1.30, 1.20, 1.10, 1.05, 1.05,
)
HEADER = [
    "day", "time", "seasonal_factor",
    *(f"p_bus{i:02d}_mw" for i in range(1, 34)),
    *(f"q_bus{i:02d}_mvar" for i in range(1, 34)),
    *(f"pv_bus{i:02d}_mw" for i in PV_BUSES),
]


def interval(index):
    """Return the relative day, start of the interval and seasonal factor."""
    day, step = divmod(index, STEPS_PER_DAY)
    hour, minute = divmod(step * STEP_MINUTES, 60)
    return day + 1, f"{hour:02d}:{minute:02d}", HOURLY[hour]


class Sample(NamedTuple):
    day: int
    time: str
    factor: float
    p: tuple[float, ...]   # MW, buses 1 through 33
    q: tuple[float, ...]   # MVAr, buses 1 through 33
    pv: tuple[float, ...]  # MW, in PV_BUSES order


def load_profiles(path=OUTPUT):
    """Read the processed values as supplied, without scaling them a second time."""
    samples = []
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, None) != HEADER:
            raise ValueError("Unexpected column names or bus order")
        for i, row in enumerate(rows):
            day, clock, factor = interval(i)
            if len(row) != len(HEADER) or row[:2] != [str(day), clock] or float(row[2]) != factor:
                raise ValueError(f"Unexpected interval, factor or column count at line {i + 2}")
            values = tuple(map(float, row[3:]))
            if not all(map(math.isfinite, values)):
                raise ValueError(f"Non-finite value at line {i + 2}")
            p, q, pv = values[:33], values[33:66], values[66:]
            total = math.fsum(pv)
            for bus, power, limit in zip(PV_BUSES, pv, PV_LIMITS_MW, strict=True):
                if not 0 <= power <= limit:
                    raise ValueError(f"PV at bus {bus} outside [0, {limit}] MW at line {i + 2}")
            if total > PV_TOTAL_MW or any(abs(x - total * w) > 1e-10 for x, w in zip(pv, SHARES)):
                raise ValueError(f"Invalid PV allocation at line {i + 2}")
            samples.append(Sample(day, clock, factor, p, q, pv))
    if len(samples) != DAYS * STEPS_PER_DAY:
        raise ValueError(f"Expected {DAYS} complete days, found {len(samples)} intervals")
    return samples


def energy(mw):
    """Integrate a series of interval powers in MW to get MWh."""
    return math.fsum(mw) * STEP_MINUTES / 60


def summarize(samples):
    print(f"{len(samples):,} intervals at {STEP_MINUTES} minutes each")
    print("Day    Load (MWh)    PV (MWh)    Peak PV (MW)    Peak Q (MVAr)")
    for day in range(1, DAYS + 1):
        rows = samples[(day - 1) * STEPS_PER_DAY : day * STEPS_PER_DAY]
        load = energy(sum(r.p) for r in rows)
        pv = [sum(r.pv) for r in rows]
        peak_q = max(sum(r.q) for r in rows)
        print(f"{day:3}    {load:10.3f}    {energy(pv):8.3f}    {max(pv):12.5f}    {peak_q:13.3f}")

    peak = max(samples, key=lambda r: math.fsum(r.pv))
    peak_mw = math.fsum(peak.pv)
    peak_count = sum(math.fsum(r.pv) == peak_mw for r in samples)
    print(f"\nPeak PV of {peak_mw:.5f} MW across {peak_count} intervals")
    print(f"First occurrence on day {peak.day} at {peak.time}")
    for bus, power in zip(PV_BUSES, peak.pv):
        print(f"  Bus {bus:2}    {power:.5f} MW")
    print(f"Active demand minus PV at this interval = {sum(peak.p) - sum(peak.pv):.5f} MW")
    return peak.day


def plot_profiles(samples, day):
    """Plot the full sample and show the five contributions on the peak PV day."""
    try:
        from matplotlib.figure import Figure
    except ImportError:
        raise SystemExit("Install Matplotlib to plot the data (python -m pip install matplotlib).")

    ink, muted, grid = "#162E46", "#52697C", "#DFE7ED"
    colors = ["#164D6A", "#16857F", "#80C9AD", "#F4B84F", "#D65E3E"]
    fig = Figure(figsize=(12, 6.7), facecolor="white")
    fig.text(.065, .93, "Load and PV generation on the 33-bus feeder",
             fontsize=19, weight="bold", color=ink)
    fig.text(.065, .885, "Ten consecutive days at five-minute resolution", fontsize=11, color=muted)
    overview = fig.add_axes([.065, .56, .905, .285])
    detail = fig.add_axes([.065, .105, .51, .29])
    for ax in (overview, detail):
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=grid, lw=.7)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, labelsize=10, colors=muted)
        ax.set_ylabel("MW", color=muted, rotation=0, labelpad=17)

    x = [i / STEPS_PER_DAY for i in range(len(samples))]
    overview.axvspan(day - 1, day, color="#ECF2F6")
    overview.plot(x, [sum(r.p) for r in samples], color=ink, lw=1.1, label="Active load")
    overview.plot(x, [sum(r.pv) for r in samples], color="#C26916", lw=1, label="Total PV")
    overview.set(xlim=(0, DAYS), ylim=(0, 6.2), yticks=[0, 2, 4, 6])
    overview.set_xticks([i + .5 for i in range(DAYS)], [f"Day {i+1}" for i in range(DAYS)])
    overview.get_xticklabels()[day - 1].set_weight("bold")
    overview.legend(loc="lower right", bbox_to_anchor=(1, 1.11), ncol=2,
                    frameon=False, fontsize=11, labelcolor=ink, borderaxespad=0)

    rows = [r for r in samples if r.day == day]
    channels = list(zip(*(r.pv for r in rows)))
    hours = [i * STEP_MINUTES / 60 for i in range(len(rows))]
    detail.set_title(f"PV output by unit on day {day}", loc="left", pad=15,
                     fontsize=13, weight="bold", color=ink)
    detail.stackplot(hours, *channels, colors=colors)
    upper_mw = math.ceil(max(sum(r.pv) for r in rows))
    detail.set(xlim=(0, 24), ylim=(0, upper_mw), yticks=range(upper_mw + 1))
    detail.set_xticks(range(0, 25, 4), [f"{h:02d}:00" for h in range(0, 25, 4)])

    table = fig.add_axes([.625, .105, .345, .29])
    table.set(xlim=(0, 1), ylim=(0, 1))
    table.set_axis_off()
    table.set_title(f"Day {day} generation", loc="left", pad=15,
                    fontsize=13, weight="bold", color=ink)
    for pos, label in zip((.065, .36, .66, .99), ("Unit", "Bus", "Peak (MW)", "Energy (MWh)")):
        table.text(pos, .975, label, ha="left" if label == "Unit" else "right",
                   va="top", color=muted, fontsize=9.5)
    for j, (bus, channel, color) in enumerate(zip(PV_BUSES, channels, colors)):
        y = .79 - j * .14
        table.scatter(.02, y, marker="s", s=75, color=color)
        table.text(.065, y, f"PV{j+1}", va="center", color=ink)
        for pos, value in zip((.36, .66, .99), (str(bus), f"{max(channel):.3f}", f"{energy(channel):.3f}")):
            table.text(pos, y, value, ha="right", va="center", color=ink)
    table.axhline(.125, color=grid, lw=1)
    totals = [sum(r.pv) for r in rows]
    for pos, value in ((.065, "Total"), (.66, f"{max(totals):.3f}"), (.99, f"{energy(totals):.3f}")):
        table.text(pos, .035, value, ha="left" if value == "Total" else "right",
                   va="center", color=ink, weight="bold")
    path = OUTPUT.with_suffix(".png")
    fig.savefig(path, dpi=150)
    print(f"Saved {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="Save a PNG next to the CSV")
    args = parser.parse_args()
    profiles = load_profiles()
    peak_day = summarize(profiles)
    if args.plot:
        plot_profiles(profiles, peak_day)
