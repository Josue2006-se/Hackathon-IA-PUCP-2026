import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from backend import semaforo as s

CFG = s.cargar_config()
V, A, R = s.VERDE, s.AMBAR, s.ROJO


class Bordes(unittest.TestCase):
    def check(self, fn, casos):
        for valor, esperado in casos:
            with self.subTest(valor=valor):
                self.assertEqual(fn(valor, CFG), esperado)

    def test_viento(self):
        self.check(s.estado_viento, [(2.99, R), (3, A), (5.99, A), (6, V), (10, V), (10.01, A), (15, A), (15.01, R)])

    def test_temperatura(self):
        self.check(s.estado_temperatura, [(7.9, A), (8, V), (25, V), (25.1, A), (29.9, A), (30, R)])

    def test_humedad(self):
        self.check(s.estado_humedad, [(50, R), (50.1, A), (60, A), (60.1, V)])

    def test_lluvia(self):
        self.check(s.estado_lluvia, [(0, V), (0.049, V), (0.05, A), (0.49, A), (0.5, R)])


class Reglas(unittest.TestCase):
    def test_combinacion(self):
        self.assertEqual(s.evaluar(8, 20, 70, 0, 9, CFG), (V, []))
        self.assertEqual(s.evaluar(8, 20, 55, 0, 9, CFG), (A, ['humedad 55 %']))
        estado, motivos = s.evaluar(2, 20, 48, 0.8, 9, CFG)
        self.assertEqual(estado, R)
        self.assertEqual(motivos, ['viento 2 km/h', 'humedad 48 %', 'lluvia 0.8 mm'])

    def test_horario(self):
        for hora, esperado in [(5, R), (6, V), (17, V), (18, R)]:
            self.assertEqual(s.evaluar(8, 20, 70, 0, hora, CFG)[0], esperado, hora)
        self.assertIn('fuera de horario', s.evaluar(8, 20, 70, 0, 5, CFG)[1])

    def test_viento_boquilla(self):
        self.assertAlmostEqual(float(s.viento_kmh(3, 4, CFG)), 5 * 3.6 * 0.7)


if __name__ == '__main__':
    unittest.main()
