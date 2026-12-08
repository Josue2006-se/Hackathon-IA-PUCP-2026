"""
Prueba obligatoria del modelo real. Necesita los pesos en models/ y en data/:
test.npz y pred_test_s10.npy, pred_test_s11.npy, pred_test_s12.npy.
"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from backend import pipeline

sys.path.insert(0, str(ROOT / 'models'))
import predict as model

SEEDS = (10, 11, 12)
NECESARIOS = pipeline.archivos_modelo() + [ROOT / 'data' / 'test.npz'] + \
    [ROOT / 'data' / f'pred_test_s{s}.npy' for s in SEEDS]


@unittest.skipUnless(all(p.exists() for p in NECESARIOS), 'faltan pesos o pred_test_sNN.npy')
class ModeloReal(unittest.TestCase):
    def test_cada_semilla_reproduce_el_notebook(self):
        with np.load(ROOT / 'data' / 'test.npz') as te:
            X, t = te['X'], te['times'].astype(str)
        W = pipeline.ventanas(X, t, t)
        no00 = np.array([k[-2:] != '00' for k in t])      # el .npy se guarda antes de la corrección 00 UTC
        try:
            for s in SEEDS:
                model.SEEDS = (s,)
                ref = np.load(ROOT / 'data' / f'pred_test_s{s}.npy')
                dif = np.abs(model.predict(W, t)[no00] - ref[no00]).max(axis=(0, 1, 2))
                print(f's{s} diferencia máxima RH,T,U,V:', dif)
                self.assertTrue((dif < 0.05).all(), f'semilla {s}: {dif}')
        finally:
            model.SEEDS = SEEDS


if __name__ == '__main__':
    unittest.main()
