# Carcasa de sobremesa con trípode (10°)

Carcasa fina para el panel **ESP32-8048S070C** (7") y un soporte de trípode que lo deja inclinado 10° hacia atrás. Se hace en Blender con `carcasa_sobremesa.py`. Las medidas de la placa son las mismas que las de la carcasa de pared (`../README.md`).

| Frente | Lado (10°) | Detrás |
|---|---|---|
| ![](render_frente.png) | ![](render_lado.png) | ![](render_detras.png) |

La imagen de la pantalla de los renders (`pantalla_demo.png`) es solo ilustrativa.

## Piezas

Los STL ya están en la postura de impresión y ninguno necesita soportes. La pieza más grande mide 182 mm, así que cabe en cualquier Bambu de cama de 256 mm (P1S, X1, A1). En la A1 mini no cabe.

| Archivo | Medidas | Cómo se imprime |
|---|---|---|
| `cuerpo.stl` | 182,1 × 122,3 × 16,9 mm | Frente y paredes en una pieza. Va con la cara vista sobre la cama; con placa texturizada queda acabado mate. El canto delantero lleva chaflán, no redondeo, para que la primera capa salga limpia. |
| `tapa.stl` | 182,1 × 122,3 × 9 mm | Va con la cara de fuera sobre la cama. Lleva topes en L que aprietan las cuatro esquinas de la placa, un reborde que la centra y rejillas de ventilación. |
| `soporte.stl` | 160 × 124 × 33 mm | Trípode: una cuna de 130 mm donde entra el canto de abajo, dos patas delante, una detrás y un nervio que une la pata de atrás con la cuna. |

**Ajustes:** PLA o PETG negro mate, capa de 0,2 mm, 3 perímetros y 15 % de relleno gyroid. Si va a estar al sol o junto a un radiador, mejor **PETG**. En total salen unos 110–130 g de filamento.

**Material:**
- 4 tornillos **M3 × 10 de cabeza plana avellanada** (DIN 965), que roscan directamente en el plástico. Si prefieres insertos de latón, pon `PILOT = 4.0` y regenera.
- 3 tacos de goma adhesivos de Ø10 mm para las patas. Tienen su hueco debajo.

## Diseño

- **Marco:** 13,25 mm a los lados y arriba. Abajo queda una barbilla de 19 mm, porque el área activa no está centrada en la placa. El labio de la cuna tapa 7 mm de esa barbilla, así que de frente el marco se ve casi igual por los cuatro lados.
- **Grosor total:** 18,9 mm. Detrás de la placa quedan **7 mm libres** para componentes (`COMP`).
- **USB-C:** sale por el lado corto izquierdo, visto de frente. El hueco mide 13 × 7,5 mm, para que entre el plástico del conector del cable. Con un cable acodado queda más limpio.
- **Tornillos:** van en las paredes de arriba y de abajo. Los de abajo quedan tapados por la cuna.
- **Soporte:** el panel solo se apoya en la cuna, sin tornillos, y se saca en vertical. Con la ranura de 19,5 mm (0,6 mm de holgura) no baila.
- **Estabilidad:** el centro de masas del panel queda a 48 mm de las patas de delante y a 60 mm de la de atrás, así que no vuelca al tocar la pantalla.

## Comprobaciones del script

Cada vez que se regenera, el script comprueba:
- que las tres piezas son estancas (*manifold*);
- que la placa cabe en el cuerpo sin chocar, y que la tapa no choca ni con el cuerpo ni con la placa;
- que el panel entra en la cuna sin chocar;
- que el centro de masas cae dentro del triángulo de las patas.

Al final escribe `TODO OK` o `HAY PROBLEMAS`.

## Antes de imprimir

1. **Mide el componente más alto de detrás de la placa.** Tiene que ser de 7 mm como mucho. Si es más, sube `COMP` y regenera.
2. Si dudas del encaje de la ventana, imprime antes la pieza de prueba de la carcasa de pared (`../prueba_ajuste.stl`). La placa y la ventana son las mismas.

## Regenerar o cambiar algo

Todas las medidas están al principio de `carcasa_sobremesa.py`: inclinación (`TILT`), patas, holguras, radio de las esquinas, etc. Se regenera así:

```bash
blender -b --python carcasa/sobremesa/carcasa_sobremesa.py              # STL + comprobaciones + .blend
blender -b --python carcasa/sobremesa/carcasa_sobremesa.py -- --render  # además, los renders (~1 min)
```

`carcasa_sobremesa.blend` tiene el conjunto montado, con materiales y cámara, para verlo o retocarlo en Blender. Las piezas de verdad salen del script: si se cambia algo a mano en Blender, el script lo sobrescribe la próxima vez que se ejecute.
