"""Optional chart renderer. Requires matplotlib. The results and verifier use the standard library."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path('results')
rates = [0, 2, 5, 10, 25, 100]
safety = json.loads((out/'sampling-safety.json').read_text())
timings = [json.loads((out/f'audit-time-{i}.json').read_text()) for i in (1, 2)]
modes = {'sample': ('Repair sampled drafts', '#a35434', 'o'),
         'expand': ('Recheck queue after a mismatch', '#135c58', 's')}
with (out/'audit-economics.csv').open('w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(('mode', 'audit_percent', 'mean_wrong_of_800', 'fraction_fully_correct',
                     'waiver_detection', 'mean_audits', 'cpu_vs_direct_run1', 'cpu_vs_direct_run2'))
    for job, metrics in safety.items():
        writer.writerow((*job.split('/'), *[metrics[k] for k in ('mean_errors', 'fraction_clean',
                         'waiver_detection', 'mean_audits')], *[t['paired_vs_direct'][job] for t in timings]))

fig, (top, bottom) = plt.subplots(2, 1, figsize=(8.0, 6.8), sharex=True)
fig.subplots_adjust(left=.12, right=.97, top=.86, bottom=.17, hspace=.35)
for ax in (top, bottom):
    ax.spines[['top', 'right']].set_visible(False)
    ax.grid(axis='y', alpha=.2)
    ax.spines[['left','bottom']].set_color('#9aa8a7')
for mode, (label, color, marker) in modes.items():
    y = [safety[f'{mode}/{p}']['mean_errors'] for p in rates]
    top.plot(range(6), y, lw=2, marker=marker, color=color, label=label)
    for i, t in enumerate(timings):
        ys = [t['paired_vs_direct'][f'{mode}/{p}'] for p in rates]
        bottom.plot(range(6), ys, lw=1.6, marker=marker, ls=['-', ':'][i], alpha=[1,.7][i],color=color)
top.set(ylim=(-7,180), ylabel='Wrong replies per 800')
top.legend(loc='upper right', frameon=False, fontsize=9)
top.set_title('Mean errors across 400 audit draws per rate', loc='left', fontsize=11, weight='bold')
bottom.set_title('CPU cost relative to recalculating every reply', loc='left', fontsize=11, weight='bold')
bottom.set(ylim=(0.6,5.15), yticks=[1,2,3,4,5], ylabel='Multiple of direct CPU', xlabel='Share of skipped replies sampled')
bottom.axhline(1, color='#364555', lw=1, ls='--')
bottom.text(.1,1.18,'Direct review',color='#364555',fontsize=9)
bottom.set_xticks(range(6),[f'{p}%' for p in rates])
fig.suptitle('Auditing saved retail replies', x=.12, y=.97, ha='left', fontsize=21, weight='bold')
fig.text(.12,.912,'Eight synthetic queues of 100 replies each',ha='left', fontsize=11, color='#42504f')
fig.text(.12,.05,'Horizontal positions mark the six tested rates. Solid and dotted lines show separate CPU runs.\n'
         'Timing covers the review pipeline with inputs in memory. Direct review corrected every reply.',
         ha='left', fontsize=8.5, color='#42504f')
fig.savefig(out/'audit-economics.png',dpi=170,facecolor='white')
