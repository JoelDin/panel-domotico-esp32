# Carcasa del panel (impresión 3D)

Carcasa a medida para el panel **ESP32-8048S070C** (7"), con espacio para añadir una batería en el futuro. La genera `generar_carcasa.py`. Las medidas salen de `pdf_tamaños_esp32_pantalla.pdf` y de las fotos del panel encendido.

| Pieza | Tamaño | Cómo imprimirla |
|---|---|---|
| `prueba_ajuste.stl` | 180 × 112 × 10,6 mm | **Imprímela primero** (unos 19 cm³). Es la cara del marco con un anillo fino alrededor de la placa: sirve para ver si la placa encaja y si la ventana coincide con la zona que se ilumina |
| `marco_frontal.stl` | 196,9 × 133,4 × 12 mm | Cara vista sobre la cama, sin soportes |
| `tapa_trasera.stl` | 196,9 × 133,4 × 19,8 mm | Tal cual sale (cara de atrás sobre la cama), sin soportes |

**Ajustes (Bambu Studio):** PLA o PETG, capa de 0,2 mm, 3 perímetros y 15 % de relleno. Para la cara vista queda mejor la placa texturizada o la lisa PEI. Si la pantalla va a estar siempre encendida y con batería dentro, mejor **PETG**, que aguanta más el calor. Las piezas miden casi 197 mm: caben en cualquier Bambu de cama de 256 mm, pero no en la A1 mini (180 mm).

**Tornillería:** 4 tornillos **M3 × 16**. Entran por detrás y roscan directamente en el plástico del marco.

## Medidas de la placa

| | mm |
|---|---|
| Placa | 175,8 × 107,8 |
| Grosor, de la cara del cristal a la parte de atrás de la placa | 8,1 |
| Del borde de la placa al área activa: lado del USB / lado opuesto | 10,3 / 11,4 |
| Del borde de la placa al área activa: arriba / abajo | 6,9 / 12,5 |
| Agujeros de las esquinas | Ø 3,3 (no se usan) |

El área activa **no está centrada** en la placa: queda 2,8 mm más arriba y 0,55 mm hacia el USB. Por eso la carcasa se centra en la ventana y no en la placa. Así el borde visible es igual por los cuatro lados (20,7 mm a los lados y 21,7 mm arriba y abajo), y la placa va algo desplazada dentro. La ventana mide 155,6 × 89,9 mm, 0,75 mm más que el área activa por cada lado.

En el PDF, el lado opuesto al USB pone 14,4 mm. Esa cifra no cuadra con el largo de la placa: 10,3 + 154,2 (área activa) + 14,4 = 178,9 mm, más que los 175,8 de la placa. En las fotos sale entre 11,4 y 12,2 mm, así que se usa 11,4. La prueba de ajuste sirve para confirmarlo.

## Montaje

1. La pantalla se mete en el marco con el cristal hacia abajo. Encaja por el contorno de la placa y no se usan sus agujeros. El flex naranja que dobla por el borde largo va en su hueco del marco (borde de abajo).
2. La tapa aprieta la placa por detrás con 8 topes en las esquinas.
3. **Orientación:** con la interfaz derecha, tal como la dibuja ahora el firmware, el USB-C sale por el lado corto de la **izquierda** (mirando el panel de frente). El flex queda abajo.
4. Para colgarla, la tapa tiene 2 ojales para tornillos de cabeza de hasta Ø 9 mm, separados 100 mm. La ranura va hacia arriba.

## Batería (para más adelante)

Dentro de la tapa hay:
- un hueco de **105 × 66 mm** para una LiPo plana de hasta ~10 mm de grosor, por ejemplo 3,7 V de 3000–5000 mAh;
- un hueco de **36 × 28 mm** para un módulo cargador con salida a 5 V, por ejemplo IP5306, o TP4056 con MT3608;
- un agujero de 9 × 4,5 mm para un interruptor SS12D00, en el lado largo de abajo.

**Ojo:** con el brillo al máximo el panel gasta unos 2,5–4 W. Una batería de 4000 mAh (~15 Wh) da para **3–5 horas**. Sirve como respaldo si se va la luz, no para tenerlo siempre sin cable.

## Si no encaja

Todas las medidas están al principio de `generar_carcasa.py`: placa, grosor, distancias del borde de la placa al área activa (`ACT_*`) y al cristal (`GLASS_*`), y holgura (`CLR`, 0,5 mm). El script comprueba que el marco pise el cristal al menos 2 mm por cada lado y que a los tornillos les quede pared. Para regenerar las piezas:

```bash
pip install manifold3d trimesh numpy
python3 generar_carcasa.py
```
