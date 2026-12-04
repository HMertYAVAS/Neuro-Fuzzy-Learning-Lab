"""Orijinal dosyalara dokunmadan deneyleri yuruten ve tum metrikleri kaydeden betik."""
from __future__ import annotations
import argparse
import csv
import json
import time
from dataclasses import asdict
from pathlib import Path
import numpy as np

from course_core import (
    ROOT, Config, examples, prepare_data, ridge_solve, rmse,
    init_fnn, train_mlp, train_random_nn, train_fnn,
    train_meta_fnn, predict, classification_metrics,
)
from optimizers import optimizer_ga, optimizer_pso
from custom_optimizers import optimizer_rsa, optimizer_gwo
from custom_models import train_custom_model, predict_custom_model

DEFAULT_MODELS = [
    'Ridge', 'kNN', 'SVM', 'RF',
    'MLP', 'ELM', 'RVFL',
    'ANFIS', 'FNN-GA', 'FNN-PSO', 'FNN-RSA', 'FNN-GWO',
]

META_OPTIMIZERS = {
    'FNN-GA': optimizer_ga,
    'FNN-PSO': optimizer_pso,
    'FNN-RSA': optimizer_rsa,
    'FNN-GWO': optimizer_gwo,
}


def _predict(model, X_in):
    """Sklearn modelleri icin custom_models, digerleri icin orijinal predict kullanir."""
    if model['kind'] == 'sklearn':
        return predict_custom_model(model, X_in)
    return predict(model, X_in)


def extended_classification_metrics(y_true, scores, classes):
    """Orijinal classification_metrics ciktisina macro_precision ve macro_recall ekler."""
    base = classification_metrics(y_true, scores, classes)
    cm = base['confusion']
    tp = np.diag(cm)
    precision = tp / np.maximum(cm.sum(0), 1)
    recall = tp / np.maximum(cm.sum(1), 1)
    base['macro_precision'] = float(precision.mean())
    base['macro_recall'] = float(recall.mean())
    return base


def _json_safe(val):
    if isinstance(val, np.ndarray):
        return _json_safe(val.tolist())
    if isinstance(val, np.generic):
        return _json_safe(val.item())
    if isinstance(val, float) and not np.isfinite(val):
        return None
    if isinstance(val, Path):
        return str(val)
    if isinstance(val, dict):
        return {str(k): _json_safe(v) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [_json_safe(v) for v in val]
    return val


def run_experiments(cfg, datasets, models):
    outdir = Path(cfg.output_dir) if cfg.output_dir else ROOT / 'results_custom' / cfg.profile
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []

    for ex in datasets:
        data = prepare_data(**{k: v for k, v in ex.items() if k != 'name'})
        X, y, Xv, yv = data['Xtrain'], data['ytrain'], data['Xval'], data['yval']

        for seed in cfg.seeds:
            initial = init_fnn(X, cfg.rules, 1, seed)

            for name in models:
                history = np.empty((0, 2))
                calls = 0
                is_meta = name in META_OPTIMIZERS
                t0 = time.perf_counter()

                if name == 'Ridge':
                    model = dict(kind='ridge', beta=ridge_solve(np.c_[np.ones(len(X)), X], y, cfg.ridge))
                elif name == 'kNN':
                    model = dict(kind='knn', X=X, y=y, k=5)
                elif name in ('SVM', 'RF'):
                    model = train_custom_model(name, X, y, data['task'], data['classes'], seed)
                elif name == 'MLP':
                    model, history = train_mlp(X, y, Xv, yv, cfg, seed)
                elif name in ('ELM', 'RVFL'):
                    model = train_random_nn(X, y, cfg, seed, direct=(name == 'RVFL'))
                elif name == 'ANFIS':
                    model, history = train_fnn(initial.copy(), X, y, Xv, yv, cfg)
                elif is_meta:
                    model, search = train_meta_fnn(initial, X, y, Xv, yv, cfg, seed, META_OPTIMIZERS[name])
                    history = search['history']
                    calls = search['evals']
                else:
                    raise ValueError(f'Bilinmeyen model: {name}')

                elapsed = time.perf_counter() - t0
                pred = _predict(model, data['Xtest']) * data['ystd'] + data['ymean']
                if not np.isfinite(pred).all():
                    raise ValueError(f'Sonlu olmayan tahmin: {ex["name"]} / {name}')

                row = dict(
                    dataset=ex['name'],
                    task=data['task'],
                    model=name,
                    seed=seed,
                    split_seed=42,
                    train_rmse=rmse(_predict(model, X), y) * data['ystd'],
                    val_rmse=rmse(_predict(model, Xv), yv) * data['ystd'],
                    test_rmse=float('nan'),
                    test_mae=float('nan'),
                    test_r2=float('nan'),
                    accuracy=float('nan'),
                    macro_precision=float('nan'),
                    macro_recall=float('nan'),
                    macro_f1=float('nan'),
                    balanced_accuracy=float('nan'),
                    seconds=elapsed,
                    fitness_evals=calls,
                    is_meta=is_meta,
                )

                confusion = np.empty((0, 0), dtype=int)
                if data['task'] == 'classification':
                    m = extended_classification_metrics(data['ytest'], pred, data['classes'])
                    confusion = m.pop('confusion')
                    row.update(m)
                    print(
                        f"{ex['name']:15s} {name:10s} seed={seed} "
                        f"Acc={row['accuracy']*100:6.2f}% Prec={row['macro_precision']:.4f} "
                        f"Rec={row['macro_recall']:.4f} F1={row['macro_f1']:.4f} ({elapsed:.2f}s)"
                    )
                else:
                    err = pred.ravel() - data['ytest']
                    den = np.sum((data['ytest'] - data['ytest'].mean()) ** 2)
                    row.update(
                        test_rmse=float(np.sqrt(np.mean(err ** 2))),
                        test_mae=float(np.mean(np.abs(err))),
                        test_r2=float(1.0 - np.sum(err ** 2) / den) if den > 0 else float('nan'),
                    )
                    print(
                        f"{ex['name']:15s} {name:10s} seed={seed} "
                        f"RMSE={row['test_rmse']:.4f} MAE={row['test_mae']:.4f} "
                        f"R2={row['test_r2']:.4f} ({elapsed:.2f}s)"
                    )

                rows.append(row)
                stem = f"{ex['name']}_{name}_seed{seed}"
                np.savez_compressed(
                    outdir / f'{stem}.npz',
                    pred=pred,
                    ytest=data['ytest'],
                    history=history,
                    confusion=confusion,
                    classes=data['classes'],
                )

    with (outdir / 'metrics.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    (outdir / 'summary.json').write_text(
        json.dumps(_json_safe(dict(config=asdict(cfg), results=rows)), indent=2),
        encoding='utf-8',
    )
    print(f'\nSonuclar kaydedildi: {outdir}')
    return outdir


def main():
    all_ex = examples()
    parser = argparse.ArgumentParser(description='FNN-RSA & FNN-GWO deney calistirici')
    parser.add_argument('--profile', choices=['smoke', 'classroom', 'repeated'], default='classroom')
    parser.add_argument('--datasets', nargs='+', choices=[e['name'] for e in all_ex], default=['yacht', 'wine'])
    parser.add_argument('--models', nargs='+', default=DEFAULT_MODELS)
    parser.add_argument('--output-dir', default='')
    args = parser.parse_args()

    cfg = Config.for_profile(args.profile)
    cfg.output_dir = args.output_dir
    selected = [e for e in all_ex if e['name'] in args.datasets]
    run_experiments(cfg, selected, args.models)


if __name__ == '__main__':
    main()
