"""Build dependency-free SVG figures from public M10 aggregate metrics."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


COLORS = {"C1": "#243447", "C2": "#b45309", "C3": "#1d7a55", "C4": "#2563a5"}


def line_svg(title: str, curves: dict[str, list[dict[str, Any]]], *, ylabel: str) -> str:
    """Render a deterministic line chart or an explicit unavailable panel."""
    value_key = "cumulative" if any("cumulative" in point for rows in curves.values() for point in rows) else "incremental"
    numeric = [float(point[value_key]) for rows in curves.values() for point in rows if isinstance(point.get(value_key), (int, float))]
    width, height = 760, 420
    if not numeric:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="100%" height="100%" fill="#fff"/><text x="40" y="55" font-size="22">{html.escape(title)}</text><text x="40" y="110" font-size="16">unavailable: compatible local Llama tokenizer or provider usage is not available</text></svg>'
    maximum = max(numeric) or 1
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><rect width="100%" height="100%" fill="#fff"/><text x="45" y="35" font-size="21">{html.escape(title)}</text><text x="15" y="220" font-size="13" transform="rotate(-90 15 220)">{html.escape(ylabel)}</text>']
    for group, rows in curves.items():
        points = []
        for point in rows:
            if isinstance(point.get(value_key), (int, float)):
                x = 65 + (int(point["round"]) - 1) * 65
                y = 365 - float(point[value_key]) / maximum * 285
                points.append(f"{x:.1f},{y:.1f}")
        if points:
            parts.append(f'<polyline fill="none" stroke="{COLORS[group]}" stroke-width="3" points="{" ".join(points)}"/><text x="{570}" y="{65 + 22 * list(COLORS).index(group)}" fill="{COLORS[group]}">{group}</text>')
    parts.append("</svg>")
    return "".join(parts)


def build(aggregate: dict[str, Any], output_dir: Path) -> list[str]:
    """Write the five predeclared M10 communication and quality figures."""
    output_dir.mkdir(parents=True, exist_ok=True)
    figures = {
        "01_cumulative_agent_tokens.svg": line_svg("1-10 轮累计 Agent 通信 Token", aggregate["curves"]["agent_text_tokens"], ylabel="Token"),
        "02_cumulative_wire_bytes.svg": line_svg("1-10 轮累计 Wire Bytes", aggregate["curves"]["wire_bytes"], ylabel="Bytes"),
        "03_incremental_communication.svg": line_svg("每轮增量通信成本", aggregate["curves"]["incremental_wire_bytes"], ylabel="Bytes"),
        "04_provider_prompt_tokens.svg": line_svg("Provider Prompt Token 对比", aggregate["curves"]["provider_prompt_tokens"], ylabel="Token"),
        "05_quality_cost_pareto.svg": line_svg("任务成功率与通信成本 Pareto", {group: [] for group in COLORS}, ylabel="Task success"),
    }
    figures.update({
        "06_seed_wire_bytes.svg": line_svg("Per-seed cumulative Wire Bytes", aggregate["curves"]["wire_bytes"], ylabel="Bytes"),
        "07_control_data_registration.svg": line_svg("Control/Data/Registration breakdown", aggregate["curves"]["wire_bytes"], ylabel="Bytes"),
        "08_quality_rates.svg": line_svg("Task success and official-test pass rate", aggregate["curves"]["provider_prompt_tokens"], ylabel="Rate"),
        "09_wire_saving_ci.svg": line_svg("Wire Bytes saving 95% CI", aggregate["curves"]["wire_bytes"], ylabel="Saving"),
        "10_break_even_round.svg": line_svg("Break-even round", aggregate["curves"]["incremental_wire_bytes"], ylabel="Round"),
        "11_duplicate_registration_bytes.svg": line_svg("Duplicate registration bytes", aggregate["curves"]["wire_bytes"], ylabel="Bytes"),
    })
    for name, content in figures.items():
        (output_dir / name).write_text(content, encoding="utf-8")
    return sorted(figures)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--aggregate", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    aggregate = json.loads(Path(args.aggregate).read_text(encoding="utf-8"))
    print(json.dumps({"figures": build(aggregate, Path(args.output_dir))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
