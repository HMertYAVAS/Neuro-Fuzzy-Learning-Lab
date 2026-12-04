"""Depoda hazir bulunmayan karsilastirma modelleri (SVM ve Random Forest)."""
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.svm import SVC, SVR


def train_custom_model(name, X, y, task, classes, seed):
    if task == 'classification':
        y_cls = classes[y.argmax(1)]
        if name == 'SVM':
            est = SVC(kernel='rbf', probability=True, random_state=seed)
        elif name == 'RF':
            est = RandomForestClassifier(n_estimators=100, random_state=seed)
        else:
            raise ValueError(f'Bilinmeyen ozel model: {name}')
        est.fit(X, y_cls)
    else:
        y_reg = y.ravel()
        if name == 'SVM':
            est = SVR(kernel='rbf')
        elif name == 'RF':
            est = RandomForestRegressor(n_estimators=100, random_state=seed)
        else:
            raise ValueError(f'Bilinmeyen ozel model: {name}')
        est.fit(X, y_reg)

    return dict(kind='sklearn', estimator=est, task=task)


def predict_custom_model(model, X):
    est = model['estimator']
    if model['task'] == 'classification':
        return est.predict_proba(X)
    return est.predict(X).reshape(-1, 1)
