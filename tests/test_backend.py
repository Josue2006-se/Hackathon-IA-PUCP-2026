import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from backend import consulta, pipeline

AHORA = datetime(2026, 12, 8, 11, tzinfo=timezone.utc)      # 06:00 en Perú
STATIC = ROOT / 'data' / 'static.npz'


def gfs_falso(precip_mm=0.0, n=85):
    t = [(AHORA - timedelta(hours=6) + timedelta(hours=k)).strftime('%Y%m%d%H') for k in range(n)]
    X = np.empty((n, 17, 13, 4), np.float32)
    X[..., 0], X[..., 1], X[..., 2], X[..., 3] = 70, 293.15, 3, 0
    return X, np.array(t), np.full((n, 17, 13), precip_mm, np.float32)


@unittest.skipUnless(STATIC.exists(), 'falta data/static.npz')
class PuntaAPunta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.fc = self.dir / 'forecast.npz'

    def tearDown(self):
        self.tmp.cleanup()

    def correr(self, **kw):
        pipeline.correr(salida=self.fc, models_dir=self.dir, ahora=AHORA, descargar=lambda: gfs_falso(**kw))

    def test_contrato_forecast(self):
        self.correr(precip_mm=0.2)
        with np.load(self.fc, allow_pickle=False) as f:
            self.assertEqual(f['Y'].shape, (72, 70, 35, 4))
            self.assertEqual(f['gfs'].shape, (72, 70, 35, 4))
            self.assertEqual(f['precip'].shape, (72, 70, 35))
            self.assertEqual(str(f['modelo']), 'prueba')
            self.assertEqual(str(f['times'][0]), '2026120811')
            self.assertEqual(f['times'].dtype, np.dtype('<U10'))
            np.testing.assert_allclose(f['precip'], 0.8, rtol=1e-5)       # 4 h x 0.2 mm

    def test_lookup(self):
        self.correr()
        r = consulta.lookup(-9.28, -77.60, forecast_path=self.fc, ahora=AHORA)
        self.assertEqual(set(r), {'celda', 'altitud_m', 'modelo', 'horas', 'mejores'})
        self.assertEqual(r['horas'][0]['hora_local'], '2026-12-08T06:00')
        self.assertEqual(set(r['horas'][0]),
                         {'hora_local', 'estado', 'motivos', 'viento_kmh', 'T_C', 'RH', 'gfs_T_C'})
        despues = consulta.lookup(-9.28, -77.60, forecast_path=self.fc, ahora=AHORA + timedelta(hours=5))
        self.assertEqual(despues['horas'][0]['hora_local'], '2026-12-08T11:00')

    def test_errores(self):
        with self.assertRaises(consulta.FueraDeZona):
            consulta.lookup(-12.05, -77.04, forecast_path=self.fc)          # Lima
        with self.assertRaises(consulta.SinPronostico):
            consulta.lookup(-9.28, -77.60, forecast_path=self.fc)
        self.correr()
        with self.assertRaises(consulta.SinPronostico):
            consulta.lookup(-9.28, -77.60, forecast_path=self.fc, ahora=AHORA + timedelta(days=10))

    def test_falla_conserva_cache(self):
        self.correr()
        antes = self.fc.read_bytes()

        def falla():
            raise ConnectionError('Open-Meteo caído')
        with self.assertRaises(ConnectionError):
            pipeline.correr(salida=self.fc, models_dir=self.dir, ahora=AHORA, descargar=falla)
        self.assertEqual(self.fc.read_bytes(), antes)

    def test_modelo_incompleto_o_roto_no_cae_a_prueba(self):
        (self.dir / 'stats.npz').write_bytes(b'x')
        with self.assertRaises(FileNotFoundError):
            self.correr()
        for p in pipeline.archivos_modelo(self.dir):
            p.write_bytes(b'x')
        with self.assertRaises(Exception):
            self.correr()
        self.assertFalse(self.fc.exists())


class Ventanas(unittest.TestCase):
    def test_horas_del_modelo(self):
        m = pipeline.cargar_predict()
        t = ['2026120800', '2026120802', '2026120803', '2026120804']
        L = m.lag_index(t, [4, 3, 2, 1, 0, -1, -2])
        self.assertEqual(L[2].tolist(), [0, 0, 1, 1, 2, 3, 3])   # t=03: falta 01 y 05, se usa la más cercana hacia t

    def test_mejores(self):
        def h(hora, estado, dia=8):
            return {'hora_local': f'2026-12-{dia:02d}T{hora:02d}:00', 'estado': estado}
        horas = [h(6, 'ambar'), h(7, 'ambar'), h(8, 'ambar'), h(9, 'verde'), h(10, 'rojo'),
                 h(11, 'verde'), h(12, 'verde'), h(6, 'verde', 9)]
        m = consulta.mejores_ventanas(horas)
        self.assertEqual([(x['estado'], x['inicio'][-5:], x['fin'][-5:]) for x in m],
                         [('verde', '11:00', '13:00'), ('verde', '09:00', '10:00'), ('verde', '06:00', '07:00')])
        self.assertEqual(consulta.mejores_ventanas([h(6, 'rojo')]), [])


if __name__ == '__main__':
    unittest.main()
