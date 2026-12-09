"""
Prueba obligatoria: models/predict.py debe reproducir el submission.csv sobre test.npz.
Necesita los pesos en models/, data/test.npz y el submission.csv de la misma corrida (raíz del repo).
"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from backend import pipeline

SUB = ROOT / 'submission.csv'
TEST = ROOT / 'data' / 'test.npz'


@unittest.skipUnless(SUB.exists() and TEST.exists() and all(p.exists() for p in pipeline.archivos_modelo()),
                     'faltan pesos, data/test.npz o submission.csv')
class ModeloReal(unittest.TestCase):
    def test_reproduce_la_submission(self):
        import pandas as pd
        with np.load(TEST) as te:
            X, t = te['X'], te['times'].astype(str)
        P = pipeline.cargar_predict().predict(X, t)
        sub = pd.read_csv(SUB)
        partes = sub['id'].str.split('_', expand=True)
        ti = partes[0].map({k: i for i, k in enumerate(t)}).values
        pred = P[ti, partes[1].astype(int).values, partes[2].astype(int).values]
        dif = np.abs(pred - sub[['RH', 'T', 'U', 'V']].values).max(0)
        print('diferencia máxima RH,T,U,V:', dif.round(5), '| filas', len(sub))
        self.assertTrue((dif < 0.002).all(), dif)      # el csv va redondeado a 3 decimales


if __name__ == '__main__':
    unittest.main()
