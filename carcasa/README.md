# Carcasa del panel (impresión 3D)

Carcasa a medida para el panel **ESP32-8048S070C** (7"), con espacio para añadir una batería en el futuro. La genera `generar_carcasa.py`.

| Pieza | Tamaño | Cómo imprimirla |
|---|---|---|
| `prueba_ajuste.stl` | 192,8 × 124,8 × 5 mm | **Imprímela primero.** Es el comienzo del marco: sirve para ver si la placa encaja y si la ventana coincide con la pantalla |
| `marco_frontal.stl` | 192,8 × 124,8 × 12 mm | Cara vista sobre la cama, sin soportes |
| `tapa_trasera.stl` | 192,8 × 124,8 × 19,8 mm | Tal cual sale (cara de atrás sobre la cama), sin soportes |

**Ajustes:** PLA o PETG, capa de 0,2 mm, 3 perímetros y 15 % de relleno. Para la cara vista queda mejor la placa texturizada o la lisa PEI. Si la pantalla va a estar siempre encendida y con batería dentro, mejor **PETG**, que aguanta más el calor.

**Tornillería:** 4 tornillos **M3 × 16**. Entran por detrás y roscan directamente en el plástico del marco.

## Montaje

1. La pantalla se mete en el marco con el cristal hacia abajo. Encaja por el contorno de la placa y no se usan sus agujeros.
2. La tapa aprieta la placa por detrás con 8 topes en las esquinas.
3. El USB-C sale por el lado corto. En la pared, ese lado queda a la derecha.
4. Para colgarla, la tapa tiene 2 ojales para tornillos de cabeza de hasta Ø 9 mm, separados 100 mm. La ranura va hacia arriba.

## Batería (para más adelante)

Dentro de la tapa hay:
- un hueco de **105 × 66 mm** para una LiPo plana de hasta ~10 mm de grosor, por ejemplo 3,7 V de 3000–5000 mAh;
- un hueco de **36 × 28 mm** para un módulo cargador con salida a 5 V, por ejemplo IP5306, o TP4056 con MT3608;
- un agujero de 9 × 4,5 mm para un interruptor SS12D00, en el lado largo de abajo.

**Ojo:** con el brillo al máximo el panel gasta unos 2,5–4 W. Una batería de 4000 mAh (~15 Wh) da para **3–5 horas**. Sirve como respaldo si se va la luz, no para tenerlo siempre sin cable.

## Si no encaja

Las medidas están al principio de `generar_carcasa.py`:
- placa de 175,8 × 107,8 mm;
- grosor de 8,1 mm;
- cristal estimado en 165 × 100 mm, centrado en la placa;
- 0,5 mm de holgura.

Se cambian ahí y se regeneran las piezas:

```bash
pip install manifold3d trimesh numpy
python3 generar_carcasa.py
```
