"""run_experiments.py ciktilarindan cok sayfali PDF raporu olusturur."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from course_core import ROOT


def _add_cover_page(pdf, summary):
    cfg = summary['config']
    rows = summary['results']
    datasets = list(dict.fromkeys(r['dataset'] for r in rows))
    models = list(dict.fromkeys(r['model'] for r in rows))

    fig = plt.figure(figsize=(11.69, 8.27))
    fig.patch.set_facecolor('white')
    ax = fig.add_axes([0.08, 0.08, 0.84, 0.84])
    ax.axis('off')

    ax.text(0.5, 0.88, 'Hibrit Zeki Sistemler - Deneysel Karsilastirma Raporu',
            ha='center', va='center', fontsize=20, fontweight='bold', color='#1f2937')
    ax.text(0.5, 0.81, 'FNN-RSA (Reptile Search Algorithm) ve FNN-GWO (Grey Wolf Optimizer) Entegrasyonu',
            ha='center', va='center', fontsize=13, color='#374151')

    info = (
        f"Profil: {cfg['profile']}\n"
        f"Veri Setleri: {', '.join(datasets)}\n"
        f"Modeller: {', '.join(models)}\n"
        f"Kural Sayisi (TSK-1): {cfg['rules']}  |  Ridge Cezasi: {cfg['ridge']}\n"
        f"Populasyon Buyuklugu: {cfg['population']}  |  Toplam Degerlendirme Butcesi (FE): {cfg['max_evals']}\n"
        f"Seed Degerleri: {cfg['seeds']}  |  Sabit Veri Bolunmesi: split42\n\n"
        "Bilimsel Kaynaklar:\n"
        "- RSA: Abualigah, L., Abd Elaziz, M., Sumari, P., Geem, Z. W., & Gandomi, A. H. (2022).\n"
        "  Reptile Search Algorithm (RSA): A nature-inspired meta-heuristic optimizer.\n"
        "  Expert Systems with Applications, 191, 116158.\n"
        "- GWO: Mirjalili, S., Mirjalili, S. M., & Lewis, A. (2014).\n"
        "  Grey Wolf Optimizer. Advances in Engineering Software, 69, 46-61.\n\n"
        "Protokol Notu:\n"
        "On isleme parametreleri yalnizca egitim verisinden ogrenilmis, model/algoritma secimi\n"
        "dogrulama verisi uzerinden yapilmis ve test verisi yalnizca nihai olcumde kullanilmistir.\n"
        "Baslangic populasyonunun degerlendirmeleri toplam FE butcesine dahildir."
    )
    ax.text(0.05, 0.70, info, ha='left', va='top', fontsize=11, linespacing=1.6,
            bbox=dict(boxstyle='round,pad=0.8', facecolor='#f8fafc', edgecolor='#cbd5e1'))

    pdf.savefig(fig)
    plt.close(fig)


def _add_table_page(pdf, dataset, task, subset):
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    ax.axis('off')
    title_task = 'Siniflandirma' if task == 'classification' else 'Regresyon'
    ax.set_title(f'Veri Seti: {dataset} ({title_task}) - Test Sonuclari Tablosu',
                 fontsize=15, fontweight='bold', pad=20)

    if task == 'classification':
        headers = ['Model', 'Seed', 'Accuracy (%)', 'Macro-Prec', 'Macro-Rec', 'Macro-F1', 'Bal. Acc (%)', 'Sure (s)', 'FE']
        table_data = [
            [
                r['model'], str(r['seed']),
                f"{r['accuracy']*100:.2f}", f"{r['macro_precision']:.4f}",
                f"{r['macro_recall']:.4f}", f"{r['macro_f1']:.4f}",
                f"{r['balanced_accuracy']*100:.2f}", f"{r['seconds']:.3f}",
                str(r['fitness_evals']) if r['fitness_evals'] else '-'
            ]
            for r in subset
        ]
    else:
        headers = ['Model', 'Seed', 'Test RMSE', 'Test MAE', 'Test R2', 'Val RMSE', 'Sure (s)', 'FE']
        table_data = [
            [
                r['model'], str(r['seed']),
                f"{r['test_rmse']:.4f}", f"{r['test_mae']:.4f}",
                f"{r['test_r2']:.4f}", f"{r['val_rmse']:.4f}",
                f"{r['seconds']:.3f}",
                str(r['fitness_evals']) if r['fitness_evals'] else '-'
            ]
            for r in subset
        ]

    tbl = ax.table(cellText=table_data, colLabels=headers, loc='center', cellLoc='center')
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.scale(1.0, 2.0)

    for (row_idx, _), cell in tbl.get_celld().items():
        if row_idx == 0:
            cell.set_facecolor('#1e3a5f')
            cell.set_text_props(color='white', fontweight='bold')
        elif row_idx % 2 == 0:
            cell.set_facecolor('#f1f5f9')
        cell.set_edgecolor('#cbd5e1')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def _add_convergence_and_plots(pdf, outdir, dataset, task, subset):
    first_seed = subset[0]['seed']
    seed_rows = [r for r in subset if r['seed'] == first_seed]

    # 1) Metasezgisel Yakinsama + Model Karsilastirma Sayfasi
    fig, axes = plt.subplots(1, 2, figsize=(11.69, 5.5), layout='constrained')
    fig.suptitle(f'{dataset} (Seed {first_seed}) - Yakinsama ve Model Karsilastirmasi',
                 fontsize=14, fontweight='bold')

    # Sol: Ortak FE yakinsama grafigi
    ax_conv = axes[0]
    has_meta = False
    for r in seed_rows:
        if r['is_meta']:
            npz = np.load(outdir / f"{dataset}_{r['model']}_seed{first_seed}.npz")
            hist = npz['history']
            if len(hist):
                ax_conv.plot(np.arange(1, len(hist) + 1), hist, lw=2, label=r['model'])
                has_meta = True
    if has_meta:
        ax_conv.set(title='Metasezgisel Yakinsama Egrileri',
                    xlabel='Amac Fonksiyonu Degerlendirme Sayisi (FE)',
                    ylabel='En Iyi Dogrulama RMSE')
        ax_conv.legend()
        ax_conv.grid(alpha=0.3)
    else:
        ax_conv.text(0.5, 0.5, 'Metasezgisel model yok', ha='center', va='center')

    # Sag: Regresyon tahmin karsilastirmasi veya Siniflandirma Macro-F1 karsilastirmasi
    ax_cmp = axes[1]
    if task == 'regression':
        ytest = None
        for r in seed_rows:
            npz = np.load(outdir / f"{dataset}_{r['model']}_seed{first_seed}.npz")
            ytest = npz['ytest']
            order = np.argsort(ytest, kind='stable')
            ax_cmp.plot(npz['pred'].ravel()[order], lw=1.2, label=r['model'])
        if ytest is not None:
            order = np.argsort(ytest, kind='stable')
            ax_cmp.plot(ytest[order], 'k-', lw=2.2, label='Gercek')
        ax_cmp.set(title='Test Tahminleri (Gercek Hedefe Gore Sirali)',
                   xlabel='Test Ornegi', ylabel='Hedef')
        ax_cmp.legend(fontsize=8)
        ax_cmp.grid(alpha=0.3)
    else:
        names = [r['model'] for r in seed_rows]
        f1s = [r['macro_f1'] for r in seed_rows]
        bars = ax_cmp.bar(names, f1s, color='#2563eb', alpha=0.85)
        ax_cmp.set(title='Modellerin Test Macro-F1 Karsilastirmasi', ylabel='Macro-F1', ylim=(0, 1.1))
        plt.setp(ax_cmp.get_xticklabels(), rotation=30, ha='right')
        for b, v in zip(bars, f1s):
            ax_cmp.text(b.get_x() + b.get_width() / 2, v + 0.02, f'{v:.3f}', ha='center', fontsize=8)
        ax_cmp.grid(axis='y', alpha=0.3)

    pdf.savefig(fig)
    plt.close(fig)

    # 2) Siniflandirma icin Karisiklik Matrisleri Sayfasi (ozellikle RSA, GWO, ANFIS ve digerleri)
    if task == 'classification':
        n = len(seed_rows)
        cols = min(4, n)
        nrows = int(np.ceil(n / cols))
        fig, axes = plt.subplots(nrows, cols, figsize=(11.69, 3.8 * nrows), layout='constrained', squeeze=False)
        fig.suptitle(f'{dataset} (Seed {first_seed}) - Test Karisiklik Matrisleri',
                     fontsize=14, fontweight='bold')
        axes_flat = axes.ravel()

        for idx, r in enumerate(seed_rows):
            ax = axes_flat[idx]
            npz = np.load(outdir / f"{dataset}_{r['model']}_seed{first_seed}.npz")
            cm = npz['confusion']
            classes = npz['classes']
            k = len(classes)

            ax.pcolormesh(cm, cmap='Blues', edgecolors='#94a3b8', linewidth=0.8, vmin=0, vmax=max(cm.max(), 1))
            ax.invert_yaxis()
            ax.set_aspect('equal')

            for (i, j), v in np.ndenumerate(cm):
                ax.text(j + 0.5, i + 0.5, str(v), ha='center', va='center',
                        color='white' if v > 0.5 * cm.max() else 'black',
                        fontsize=10, fontweight='bold')

            ax.set(title=f"{r['model']} (Acc: {r['accuracy']*100:.1f}%)",
                   xlabel='Tahmin', ylabel='Gercek',
                   xticks=np.arange(k) + 0.5, yticks=np.arange(k) + 0.5,
                   xticklabels=[f'{c:g}' for c in classes],
                   yticklabels=[f'{c:g}' for c in classes])

        pdf.savefig(fig)
        plt.close(fig)


def generate_pdf(results_dir, pdf_name='deney_raporu.pdf'):
    outdir = Path(results_dir)
    summary_path = outdir / 'summary.json'
    if not summary_path.exists():
        raise FileNotFoundError(f'summary.json bulunamadi: {summary_path}')

    summary = json.loads(summary_path.read_text(encoding='utf-8'))
    rows = summary['results']
    pdf_path = outdir / pdf_name

    with PdfPages(pdf_path) as pdf:
        _add_cover_page(pdf, summary)
        for dataset in dict.fromkeys(r['dataset'] for r in rows):
            subset = [r for r in rows if r['dataset'] == dataset]
            task = subset[0]['task']
            _add_table_page(pdf, dataset, task, subset)
            _add_convergence_and_plots(pdf, outdir, dataset, task, subset)

    print(f'PDF raporu olusturuldu: {pdf_path}')
    return pdf_path


def main():
    parser = argparse.ArgumentParser(description='Deney sonuclarindan PDF raporu olusturur')
    parser.add_argument('--results-dir', default=str(ROOT / 'results_custom' / 'classroom'))
    parser.add_argument('--output', default='deney_raporu.pdf')
    args = parser.parse_args()
    generate_pdf(args.results_dir, args.output)


if __name__ == '__main__':
    main()
