#!/usr/bin/env python3
"""Draws the five charts from the files in data/. Standard library only; the same data always gives the same bytes.

  python3 benchmarks/generate_charts.py [--data DIR] [--out DIR]

Optional files (a panel says "not measured yet" while its file is missing):
  results_z0.jsonl      one line per arm, same shape as experiments.jsonl plus:
                        arm "Z0_L0" | "Z0_S0" | "Z0_S0_GSQ" | "Z0_R0_ORIG" | "Z0_R0", quant "Q5" | "GSQ", engine_label,
                        status "ok" | "failed", note. The last line of an arm wins.
  conv_cache_test.json  {"rows": [{"setting": "current" | "proposed", "main_tokens": N, "reused": N, "prompt_ms": N}],
                         "outputs_identical": true | false}
"""
import argparse, json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, PAD = 1000, 28
STYLE = '''
svg{--bg:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--c1:#257de0;--c2:#f47230;--c3:#00b894;--c4:#f2a600;--c5:#ee7fac;--c6:#008a17;--soft:#9dc8f7;--good:#0aac23;--mute:#c2c2c2}
@media(prefers-color-scheme:dark){svg{--bg:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--c1:#338ced;--c2:#e76624;--c3:#00a888;--c4:#d28e05;--c5:#e24d8b;--c6:#0aac23;--soft:#1757ac;--mute:#5a5a5a}}
text{font-family:system-ui,-apple-system,"Segoe UI",Roboto,"DejaVu Sans",sans-serif;fill:var(--ink);font-size:13px}
.h{font-size:21px;font-weight:650}.s,.n,.t{fill:var(--ink2)}.s{font-size:13px}.n{font-size:12px}.t{font-size:11px}
.p{font-size:15px;font-weight:600}.v{font-weight:600}.g{stroke:var(--grid)}.a{stroke:var(--axis)}
'''


def num(v, digits=1):
    return f'{v:,.{digits}f}'.replace(',', ' ')


class Svg:
    def __init__(self, title, subtitle):
        self.title, self.parts, self.y = title, [], 40
        self.text(PAD, self.y, title, 'h')
        for line in subtitle:
            self.y += 20
            self.text(PAD, self.y, line, 's')
        self.y += 16

    def text(self, x, y, value, cls='', anchor='start', fill=None):
        style = f' style="fill:{fill}"' if fill else ''
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{style}>{escape(str(value))}</text>')

    def line(self, x1, y1, x2, y2, cls='g'):
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}"/>')

    def bar(self, x, y, w, h, color, tip):
        """Square at the baseline, rounded at the data end."""
        r = min(4, w / 2)
        self.parts.append(f'<path d="M{x:.1f} {y:.1f}h{w - r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - 2 * r:.1f}q0 {r:.1f} -{r:.1f} {r:.1f}h-{w - r:.1f}z" style="fill:var(--{color})"><title>{escape(tip)}</title></path>')

    def rect(self, x, y, w, h, color, tip=''):
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" style="fill:var(--{color})"><title>{escape(tip)}</title></rect>')

    def panel(self, title, subtitle, x=PAD, y=None):
        """Panel heading. Returns the y where its content starts."""
        if y is None:
            self.y += 30
            y = self.y
        self.text(x, y, title, 'p')
        self.text(x, y + 18, subtitle, 'n')
        return y + 30

    def bars(self, rows, unit, top, digits=1, ticks=4, x0=330, x1=650, y=None):
        """rows: (label, value, note, color). One horizontal bar each, all from zero."""
        y0 = self.y if y is None else y
        height = 30 * len(rows)
        for i in range(ticks + 1):
            x = x0 + (x1 - x0) * i / ticks
            self.line(x, y0, x, y0 + height, 'a' if i == 0 else 'g')
            self.text(x, y0 + height + 15, f'{top * i / ticks:g}' + (f' {unit}' if i == ticks else ''), 't', 'middle')
        for i, (label, value, note, color) in enumerate(rows):
            y = y0 + 30 * i
            self.text(x0 - 10, y + 19, label, '', 'end')
            self.bar(x0, y + 6, (x1 - x0) * value / top, 18, color, f'{label}: {num(value, digits)} {unit}')
            self.text(x0 + (x1 - x0) * value / top + 7, y + 19, num(value, digits), 'v')
            self.text(x1 + 70, y + 19, note, 'n')
        self.y = y0 + height + 24

    def legend(self, items, x, y):
        for label, color in items:
            self.rect(x, y - 9, 10, 10, color)
            self.text(x + 15, y, label, 'n')
            x += 15 + 6.6 * len(label) + 18

    def empty(self, message):
        self.text(PAD, self.y + 18, message, 'n')
        self.y += 34

    def save(self, path, source):
        self.y += 20
        for line in source:
            self.text(PAD, self.y, line, 't')
            self.y += 15
        height = int(self.y + 8)
        body = '\n'.join(self.parts)
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-label="{escape(self.title, quote=True)}">\n<style>{STYLE}</style>\n<rect width="{W}" height="{height}" style="fill:var(--bg)"/>\n{body}\n</svg>\n')
        print(path.name, height)


def median(row, test, field):
    return ((row['per_test'].get(test) or {}).get(field) or {}).get('median')


class Data:
    def __init__(self, folder):
        read = lambda name: [json.loads(line) for line in open(folder / name) if line.strip()]
        self.exp = {row['exp_id']: row for row in read('experiments.jsonl') if row['kind'] == 'summary'}
        self.curated = json.loads((folder / 'curated.json').read_text())
        self.counts = json.loads((folder / 'counts.json').read_text())
        self.z0 = {row['arm']: row for row in read('results_z0.jsonl') if row.get('kind', 'summary') == 'summary'} if (folder / 'results_z0.jsonl').exists() else {}
        cache = folder / 'conv_cache_test.json'
        self.cache = json.loads(cache.read_text()) if cache.exists() else None

    def decode(self, row, label, color='c1'):
        """Short prompts (S): median on the bar; mean, n and acceptance next to it."""
        s = row['per_test']['S']
        d, accept = s['decode_tok_s'], s.get('accept_rate')
        note = f"mean {num(d['mean'])} · n={d['n']}" + (f' · accept {accept:.2f}' if accept else '')
        return label, d['median'], note, color


def chart_1(d):
    c = Svg('From stock engines to the current build on 3x P102-100', [
        'Decode speed on four short prompts, and prompt reading in one panel. Medians in tokens per second; higher is better.',
        'Compare bars only inside one panel: model file, weights, sampling and test suite differ between panels.'])
    c.y = c.panel('Level 0 and today, measured in one session', 'Same cards; greedy, quick suite. Whole setups: context length and draft heads differ')
    q5 = [a for a in ('Z0_L0', 'Z0_S0', 'Z0_R0_ORIG', 'Z0_R0') if a in d.z0]
    for quant, arms in (('Q5', q5), ('GSQ', [a for a in d.z0 if a not in q5])):
        ok = [d.z0[a] for a in arms if d.z0[a]['status'] == 'ok']
        if ok and quant == 'GSQ':
            c.y = c.panel('Level 0 fallback on the smaller GSQ file', 'Not comparable with the Q5 bars above')
        if ok:
            rows = [d.decode(r, r['engine_label'], 'c1' if r['arm'].startswith('Z0_R0') else 'soft') for r in ok]
            c.bars(rows, 'tok/s', 140, ticks=7)
            for field, name, unit in (('prefill_tok_s', 'Prompt reading, about 2K tokens', 'tok/s'),):
                got = [(r['engine_label'], median(r, 'B', field), f"n={r['per_test']['B'][field]['n']}", 'c1' if r['arm'].startswith('Z0_R0') else 'soft') for r in ok if median(r, 'B', field)]
                if got:
                    c.y = c.panel(name, 'Same session, test B')
                    top = max(v for _, v, _, _ in got)
                    c.bars(got, unit, next(t for t in (400, 800, 1200, 2000, 4000, 8000) if t >= top))
        for a in arms:
            if d.z0[a]['status'] != 'ok':
                c.empty(f"{d.z0[a]['engine_label']}: did not run. {d.z0[a].get('note', '')}")
    if not d.z0:
        c.empty('Not measured yet. This panel fills in from data/results_z0.jsonl.')
    e = d.exp
    c.y = c.panel('Night of 20 December: Qwen4-35B-A3B GSQ (IQ3_XXS)', 'Greedy. The starting point was already a tuned build, not a stock engine')
    c.bars([d.decode(e['E000'], 'E000 earlier production', 'soft'), d.decode(e['E075'], 'E075 end of the night')], 'tok/s', 140, ticks=7)
    c.y = c.panel('Q5_K_S, original weights, 23 December', 'Greedy, quick suite')
    c.bars([d.decode(e['E093'], 'E093 first Q5 benchmark', 'soft'), d.decode(e['E130'], 'E130 older KV cells in RAM', 'soft'), d.decode(e['E157'], 'E157 output head on two cards')], 'tok/s', 140, ticks=7)
    c.y = c.panel('Q5_K_S, production weights, 24 and 25 December', 'Greedy, full suite. E365 was the peak but was never deployed; COMBO3 is what runs')
    c.bars([d.decode(e['E259'], 'E259 baseline of the day', 'soft'), d.decode(e['E365'], 'E365 COMBO, not deployed', 'soft'), d.decode(e['E387'], 'E387 COMBO3, deployed')], 'tok/s', 140, ticks=7)
    return c, ['Source: experiments.jsonl (suites full and quick), results_z0.jsonl. Accept = share of drafted tokens that were accepted.']


def chart_2(d):
    e = d.exp
    c = Svg('One night of prompt-reading work, 20 December', ['Qwen4-35B-A3B GSQ (IQ3_XXS) on 3x P102-100, greedy.'])
    c.y = c.panel('Prompt reading speed, 8K-token prompt', 'Median tokens per second, higher is better. Step 1 undid a setting of our own that hurt on these cards')
    steps = [('E025', 'Start of the night'), ('E026', '1. Layer-major mode off'), ('E059', '2. New int8 prompt kernels'), ('E069', '3. New split, 768-token chunks')]
    rows, before = [], None
    for exp, label in steps:
        t = e[exp]['per_test']['C']['prefill_tok_s']
        rows.append((f'{label} ({exp})', t['median'], (f"x{t['median'] / before:.2f} · " if before else '') + f"n={t['n']}", 'c1' if before else 'soft'))
        before = t['median']
    c.bars(rows, 'tok/s', 1600, digits=0)
    c.text(PAD, c.y + 8, f"All steps together: x{rows[-1][1] / rows[0][1]:.1f}. Without step 1, which only removed our own handicap: x{rows[-1][1] / rows[1][1]:.1f}.", 's')
    c.y += 12
    y = c.panel('Time to first token, before (E000) and after (E075)', 'Median seconds, lower is better, n=3 per bar, full suite')
    rows = []
    for test in 'ABCD':
        tokens = median(e['E000'], test, 'prompt_tokens')
        for exp, color in (('E000', 'soft'), ('E075', 'c1')):
            value = median(e[exp], test, 'ttft_ms') / 1000
            note = f"{100 * (value / (median(e['E000'], test, 'ttft_ms') / 1000) - 1):.0f}%" if exp == 'E075' else ''
            rows.append((f'{num(tokens, 0)} tokens, {exp}', value, note, color))
    c.bars(rows, 's', 40, y=y)
    return c, ['Source: experiments.jsonl, tests C (first panel) and A to D (second panel).']


def chart_3(d):
    e = d.exp
    c = Svg('Q5_K_S progress, with the weak spots shown', [
        'Decode speed on four short prompts, tokens per second. Bars are medians; higher is better.',
        'Runs of one configuration differ by 2 to 3%, so smaller steps are not evidence of a gain.'])
    c.y = c.panel('Original weights, greedy', 'Quick suite')
    c.bars([d.decode(e['E093'], 'E093 first Q5 benchmark', 'soft'), d.decode(e['E157'], 'E157 KV and output-head changes')], 'tok/s', 140, ticks=7)
    c.y = c.panel('Production weights, greedy', 'Full suite')
    c.bars([d.decode(e['E259'], 'E259 baseline of the day', 'soft'), d.decode(e['E283'], 'E283 int8 kernels', 'soft'), d.decode(e['E310'], 'E310 paired rows, 4-bit draft head', 'soft'), d.decode(e['E365'], 'E365 COMBO, not deployed', 'soft'), d.decode(e['E387'], 'E387 COMBO3, deployed')], 'tok/s', 140, ticks=7)
    c.y = c.panel('Production weights, production sampling: what a user feels', 'Different sessions, so the first and last bar are a hint, not a paired test')
    c.bars([d.decode(e['E234'], 'E234 previous production', 'soft'), d.decode(e['E285'], 'E285 int8 kernels', 'soft'), d.decode(e['E389'], 'E389 COMBO3, deployed')], 'tok/s', 140, ticks=7)
    draft = d.curated['draft_ms_per_window']['rows']
    c.y = c.panel('Time spent drafting, per window', 'Milliseconds, production sampling, lower is better. The clearest gain of COMBO3')
    c.bars([(f'{exp} {label}', value, '' if i == 0 else f'{100 * (value / draft[0][2] - 1):.0f}%', 'c1' if i else 'soft') for i, (exp, label, value) in enumerate(draft)], 'ms', 2.5, digits=2, ticks=5)
    return c, ['Source: experiments.jsonl; draft times from curated.json. Accept = share of drafted tokens that were accepted.']


def chart_4(d):
    e, tests = d.exp, ('L32', 'L64', 'L128')
    c = Svg('Long prompts: 37K, 77K and 153K tokens', ['Q5_K_S on 3x P102-100, greedy. Every point is a single run (n=1): read trends, not small gaps.'])
    groups = [('Original weights', [('E140', 'all KV cells in VRAM', 'c1'), ('E152', 'older KV cells in RAM', 'c2')]),
              ('Production weights', [('E311', 'paired rows', 'c1'), ('E376', 'COMBO2', 'c2'), ('E388', 'COMBO3', 'c3')])]
    top = c.y + 34
    width, height, gap = 442, 170, 60
    for g, (name, series) in enumerate(groups):
        x0 = PAD + g * (width + gap)
        for m, (field, title, low, high) in enumerate((('decode_tok_s', 'decode, tok/s', 60, 110), ('prefill_tok_s', 'prompt reading, tok/s', 400, 700))):
            y0 = top + m * (height + 74)
            c.text(x0, y0 - 14, f'{name}: {title}', 'p')
            xs = [x0 + 40 + i * (width - 100) / 2 for i in range(3)]
            at = lambda v: y0 + height - (v - low) / (high - low) * height
            for i in range(6 if m == 0 else 4):
                v = low + i * (10 if m == 0 else 100)
                c.line(x0 + 30, at(v), x0 + width - 30, at(v), 'g' if i else 'a')
                c.text(x0 + 24, at(v) + 4, v, 't', 'end')
            for x, tokens in zip(xs, ('37K', '77K', '153K')):
                c.text(x, y0 + height + 16, tokens, 't', 'middle')
            for exp, label, color in series:
                points = [(x, at(median(e[exp], t, field))) for x, t in zip(xs, tests)]
                c.parts.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" style="fill:none;stroke:var(--{color});stroke-width:2"/>')
                for (x, y), t in zip(points, tests):
                    c.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" style="fill:var(--{color});stroke:var(--bg);stroke-width:2"><title>{exp} {label}, {t}: {median(e[exp], t, field)}</title></circle>')
        c.legend([(f'{exp} {label}', color) for exp, label, color in series], x0, top + 2 * height + 74 + 40)
    c.text(PAD, top + 2 * height + 74 + 62, 'Vertical axes do not start at zero.', 't')
    c.y = top + 2 * height + 74 + 70
    y = c.panel('Exact values', 'Decode / prompt reading in tok/s, with the draft acceptance of that run in brackets')
    for i, (exp, label, _) in enumerate(s for _, group in groups for s in group):
        c.text(PAD, y + 30 + 20 * i, f'{exp} {label}', '')
        for x, t in zip((330, 550, 770), tests):
            c.text(x, y + 30 + 20 * i, f"{median(e[exp], t, 'decode_tok_s'):.1f} / {median(e[exp], t, 'prefill_tok_s'):.0f}  ({e[exp]['per_test'][t]['accept_rate']:.2f})", '')
    for x, t in zip((330, 550, 770), ('37K', '77K', '153K')):
        c.text(x, y + 8, t, 'n')
    c.y = y + 30 + 20 * 5
    c.y = c.panel('Returning to a conversation after a side task', 'Seconds to read the prompt again, lower is better')
    if d.cache:
        rows = sorted(d.cache['rows'], key=lambda r: (r['main_tokens'], r['setting'] != 'current'))
        most = max(r['prompt_ms'] for r in rows) / 1000
        c.bars([(f"{num(r['main_tokens'], 0)} tokens, {r['setting']} setting", r['prompt_ms'] / 1000, f"{num(r['reused'], 0)} tokens reused", 'soft' if r['setting'] == 'current' else 'c1') for r in rows], 's', next(t for t in (1, 4, 10, 20, 40, 80, 120, 200, 400) if t >= most), digits=2)
        c.text(PAD, c.y + 8, 'Greedy answers were identical with both settings.' if d.cache['outputs_identical'] else 'Not bit-exact: both answers after a cached return differed from the uncached ones.', 's')
        c.y += 12
    else:
        c.empty('Not measured yet. This panel fills in from data/conv_cache_test.json.')
    return c, ['Source: experiments.jsonl, suite long, tests L32, L64 and L128 (37 351, 76 505 and 152 604 tokens); conv_cache_test.json.']


def chart_5(d):
    c = Svg('How the agents worked, and what one draft step costs', ['Three AI agents proposed, built and measured changes; the owner set the goals and the rules.'])
    x0, x1 = PAD, W - PAD

    def stack(y, parts, total, scale, h=34):
        x = x0
        for label, value, color, ink in parts:
            w = (x1 - x0) * value / scale
            c.rect(x, y, w - 2, h, color, f'{label}: {value}')
            if w > 44:
                c.text(x + w / 2 - 1, y + h / 2 + 5, value if isinstance(value, int) else f'{value:.3f}', 'v', 'middle', ink)
            x += w
    ideas = d.curated['ideas']
    y = c.panel('17 written proposals (CL-001 to CL-017): most were rejected', 'Status in the shared recommendations file')
    counts = [(k, len(ideas[k])) for k in ('confirmed', 'rejected', 'open')]
    stack(y, [(k, n, col, ink) for (k, n), col, ink in zip(counts, ('good', 'mute', 'c1'), ('#fff', 'var(--ink)', '#fff'))], 17, 17)
    c.legend([(f'{k} {n}', col) for (k, n), col in zip(counts, ('good', 'mute', 'c1'))], x0, y + 54)
    c.y = y + 62
    who = d.counts['ids_by_operator']
    y = c.panel(f"{d.counts['experiment_ids']} experiment ids, by the agent that ran them on the GPUs", f"{d.counts['ids_with_summary']} have a summary; {num(d.counts['single_runs'], 0)} single runs in total")
    stack(y, [('Gemini', who['gemini'], 'c1', '#fff'), ('Claude', who['claude'], 'c2', '#fff')], 0, d.counts['experiment_ids'])
    c.legend([(f"Gemini {who['gemini']}", 'c1'), (f"Claude {who['claude']}", 'c2')], x0, y + 54)
    c.text(x0, y + 76, 'Run counts are not a score. Claude also wrote proposals and patches that Gemini measured; Codex ran nothing on the GPUs and supplied patches,', 'n')
    c.text(x0, y + 92, 'analysis and quality reviews.', 'n')
    c.y = y + 98
    step = d.curated['mtp_step_ms']
    y = c.panel('One draft step, milliseconds', 'Profiler runs before and after the new kernel for the 4-bit draft head')
    colors = ('c1', 'c2', 'c3', 'c4', 'c5', 'c6')
    for i, k in enumerate(('before', 'after')):
        row, yy = step[k], y + 14 + i * 62
        c.text(x0, yy, f"{row['label']}: {row['total']:.3f} ms", '')
        stack(yy + 8, [(p, v, col, '#0b0b0b' if col == 'c4' else '#fff') for p, v, col in zip(step['parts'], row['values'], colors)], 0, step['before']['total'], 28)
    c.legend(list(zip(step['parts'], colors)), x0, y + 146)
    c.y = y + 152
    return c, ['Source: curated.json (recommendations file, profiler runs E386 and E390), counts.json. Parts are rounded and add up to the totals.']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--data', type=Path, default=HERE / 'data')
    p.add_argument('--out', type=Path, default=HERE / 'charts')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    data = Data(a.data)
    for name, chart in (('chart_01_zero_to_hero', chart_1), ('chart_02_gsq_night_prefill_ttft', chart_2), ('chart_03_q5_honest_progress', chart_3), ('chart_04_long_context_and_cache', chart_4), ('chart_05_agents_and_funnel', chart_5)):
        svg, source = chart(data)
        svg.save(a.out / f'{name}.svg', source)


if __name__ == '__main__':
    main()
