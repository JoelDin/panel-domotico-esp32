# Panel domótico con ESP32 + Home Assistant

Panel táctil de pared de 7" para controlar la casa **en local, sin depender de la nube**: luces, persianas,
deshumidificador, consumo eléctrico, tiempo y un **plano interactivo** de la vivienda (plantas y fachadas) en
el que cada luz y cada persiana aparecen en su sitio real.

- **Cerebro:** Home Assistant en Docker sobre una Raspberry Pi.
- **Panel:** placa Sunton **ESP32-8048S070C** (ESP32-S3, pantalla 800×480 con táctil capacitivo GT911)
  programada con **ESPHome + LVGL**.
- **Aparatos:** enchufes, interruptores y motores de persiana **Tuya / Smart Life** controlados en local con
  [Tuya Local](https://github.com/make-all/tuya-local), sin pasar por la nube de Tuya.

> La casa de este repositorio (habitaciones, plano, orientación y nombres) es **un ejemplo inventado**. En
> [Adaptarlo a tu casa](#adaptarlo-a-tu-casa) se explica qué hay que cambiar para usarlo en otra vivienda.
> Los textos de la pantalla están en gallego.

| Piso 1 | Piso 2 |
|---|---|
| ![Plano del piso 1](docs/img/plano_piso1.png) | ![Plano del piso 2](docs/img/plano_piso2.png) |
| **Fachada principal** | **Fachada lateral** |
| ![Fachada principal](docs/img/plano_fachada_0.png) | ![Fachada lateral](docs/img/plano_fachada_1.png) |

*Vistas previas del plano generadas por `esphome/tools/gen_plano.py`, con todo encendido y las persianas a medias.*

---

## Cómo funciona

```
┌──────────────────────┐   API nativa de HA (WiFi local, cifrada)   ┌───────────────────────────┐
│ Panel ESP32 7"       │ ◄────────────────────────────────────────► │ Raspberry Pi              │
│ ESPHome + LVGL       │                                            │ Home Assistant (Docker)   │
└──────────────────────┘                                            └─────────────┬─────────────┘
                                                                                  │ local
                                                    ┌─────────────────────────────┴──────────────┐
                                                    │ Aparatos Tuya (Tuya Local): luces,         │
                                                    │ persianas, medidor de consumo, deshumidif. │
                                                    └────────────────────────────────────────────┘
```

1. **Home Assistant** conecta todos los aparatos, guarda su estado y ejecuta las automatizaciones.
2. **El panel no habla con los aparatos**: solo con Home Assistant, por su API nativa (cifrada con una clave).
   Se suscribe a las entidades que muestra (luces, persianas, sensores) y, cuando se toca algo, llama a una
   acción de HA (`light.toggle`, `cover.set_cover_position`…).
3. **La interfaz** está hecha con LVGL. Las páginas y sus widgets se describen en YAML
   (`esphome/packages/lvgl-ui.yaml`), y la lógica que no cabe en YAML está en C++ (`esphome/panel_helpers.h`):
   tabla de persianas, textos de estado, mini-gráficas, navegación, plano y cálculo del sol.
4. **El plano no se dibuja a mano**: `esphome/tools/gen_plano.py` lee las medidas de la casa (salas, puertas,
   ventanas, luces) y genera los widgets LVGL de cada planta y de cada fachada, más un script que enlaza cada
   luz y cada persiana con sus elementos. Además comprueba que ningún texto o botón se solape con otro.
5. **El sol se calcula en el propio panel** (fórmulas de la NOAA) a partir de las coordenadas de la casa. Con
   la orientación de cada ventana, el detalle de una persiana dice si le da el sol ahora y hasta qué hora.

### Páginas del panel

| Página | Qué muestra |
|---|---|
| **Inicio** | Saludo y fecha, tiempo y consumo, las habitaciones con aparatos y accesos rápidos |
| **Luces** | Una tarjeta por luz, más *encender todas* y *apagar todas* |
| **Persianas** | Todas las persianas por piso, más *subir*, *parar* y *bajar todas* |
| **Clima** | Deshumidificador: humedad actual y objetivo, aviso de depósito lleno, velocidad y encendido |
| **Cámaras** | Hueco preparado para cámaras (pendiente) |
| **Métricas** | Temperatura, humedad, consumo y sol, con gráficas de las últimas 2 h. Arco de consumo frente a la potencia contratada, con aviso a pantalla completa si se acerca al límite |
| **Plano** | Plantas y las cuatro fachadas (se giran con ◀ ▶ o deslizando el dedo). Las salas se iluminan cuando su luz está encendida y cada ventana muestra su persiana. Tocar una sala enciende o apaga su luz |
| **Automatizacións** | Interruptor del modo *Fora da casa* y su fase actual |
| *Detalle de persiana* | Ventana dibujada cuya persiana se arrastra con el dedo, botones 100/75/25/0 % y una tarjeta que dice si le da el sol |
| *Reposo* | Tras 2 min sin tocarla: reloj, fecha, tiempo y una imagen. Al tocarla, vuelve a la interfaz |

### Automatizaciones (`home-assistant/automations.yaml`)

- **Fora da casa** (`input_boolean.fora_da_casa`): simula que hay gente en casa cuando no hay nadie.
  - Persianas: cada 15 min se reajustan al azar dentro de un rango que depende de la hora y de si les da el
    sol (más bajadas con sol directo, a medias por la noche para que se vean las luces).
  - Luces: al anochecer se encienden y apagan al azar; de madrugada, de vez en cuando, una se enciende unos
    segundos.
- **Aviso de consumo alto**: notificación al móvil si el consumo se acerca a la potencia contratada.

### Vigilante de IP de Tuya (`home-assistant/tuya-ip-watch/`)

Tuya Local se configura por IP: si el router cambia la IP de un aparato, este queda "no disponible". Este
servicio (Python + systemd, en la Raspberry) escucha los anuncios UDP que cada aparato Tuya emite cada pocos
segundos, en los que van su MAC y su IP. Si un aparato aparece en otra IP, se la cambia en Home Assistant y
lo recarga. También mantiene entradas ARP fijas para los aparatos que no contestan a ARP.

---

## Material

| Pieza | Notas |
|---|---|
| Raspberry Pi 3 B+ o superior | Con DietPi o Raspberry Pi OS (64 bits) |
| Sunton ESP32-8048S070C | Pantalla de 7", 800×480, ESP32-S3 con 8 MB de PSRAM |
| Cargador USB-C de 2 A o más | Con menos, el panel puede reiniciarse |
| Aparatos Tuya / Smart Life | Luces, motores de persiana, medidor de consumo… Sirve cualquier aparato que exponga entidades en HA |
| Carcasa impresa en 3D (opcional) | En `carcasa/`, con hueco para una batería |

---

## Adaptarlo a tu casa

El panel viene configurado para la casa de ejemplo: **4 luces, 11 persianas, un medidor de consumo y un
deshumidificador**. Para otra vivienda hay que decirle qué aparatos hay, cómo se llaman en Home Assistant y
cómo es la casa. Estos son los pasos, en orden.

### 1. Home Assistant en la Raspberry

```bash
# En la Raspberry
sudo mkdir -p /opt/homeassistant && cd /opt/homeassistant
sudo cp /ruta/al/repo/home-assistant/docker-compose.yml .
sudo docker compose up -d          # HA queda en http://IP-DE-LA-PI:8123
```

- Cambia `TZ` en `docker-compose.yml` si no estás en la zona horaria de Madrid.
- **HACS** (necesario para Tuya Local) se instala a mano, porque la versión Container no tiene add-ons:

  ```bash
  docker exec -it homeassistant bash -c "wget -O - https://get.hacs.xyz | bash -"
  docker restart homeassistant
  ```
  Luego: Ajustes → Dispositivos y servicios → Añadir integración → HACS.

### 2. Los aparatos en Home Assistant

1. Instala **Tuya Local** desde HACS (repositorio personalizado `make-all/tuya-local`) y añade cada aparato.
   Necesitas su `device_id` y su `local_key`, que se sacan una sola vez de la cuenta de desarrollador de Tuya
   (Tuya IoT Platform). Después todo funciona sin nube.
2. **Reserva una IP fija para cada aparato en el router** (DHCP estático). Si no puedes, usa el vigilante de IP
   (paso 11).
3. Apunta el **id de entidad** de cada aparato: `light.luz_salon`, `cover.persiana_cocina`… Si una luz aparece
   como interruptor, usa la ayuda *Cambiar tipo de dispositivo* para convertirla en luz.
4. Añade una integración del tiempo (por ejemplo *Met.no*) y apunta el id de su entidad `weather.*`.

### 3. Credenciales y nombre de la casa

```bash
cp esphome/secrets.yaml.example esphome/secrets.yaml
```

Rellena `secrets.yaml` (**nunca se sube al repositorio**, está en `.gitignore`):
- `wifi_ssid` y `wifi_password`: tu WiFi.
- `api_key`: genera una con `openssl rand -base64 32`.
- `ap_password`: contraseña de la WiFi de emergencia que crea el panel si no puede conectarse.
- `latitude`/`longitude` y `home_lat`/`home_lon`: coordenadas **aproximadas** (con 1–2 decimales basta).

En `esphome/panel-8048s070.yaml`, en `substitutions`, cambia `home_name` y `signature` (los textos de la
pantalla de reposo). La imagen de reposo es `esphome/images/casa.png`: puedes poner la que quieras.

### 4. Las luces

Cada luz tiene un **índice** (0, 1, 2…). En la casa de ejemplo: 0 salón·cocina, 1 pasillo, 2 estudio, 3 exteriores.

| Dónde | Qué cambiar |
|---|---|
| `esphome/panel-8048s070.yaml` → `packages` | Una línea `l_<id>: !include packages/light.yaml` por luz, con su `idx`, su `entity` y su habitación de Inicio (`room`) |
| `esphome/packages/lvgl-ui.yaml` → página *Luces* | Una tarjeta `widgets/light_tile.yaml` por luz (nombre, icono y posición) y las listas de *encender/apagar todas* |
| `esphome/panel_helpers.h` | `N_LIGHTS` = número de luces |
| `esphome/tools/gen_plano.py` | `LIGHTS`: índice → entidad |

### 5. Las persianas

Cada persiana también tiene un **índice**, que es su fila en la tabla `COVERS` de `esphome/panel_helpers.h`.

| Dónde | Qué cambiar |
|---|---|
| `esphome/panel_helpers.h` → `COVERS` | Una fila por persiana: entidad de HA, nombre en pantalla y piso |
| `esphome/panel_helpers.h` → `COVER_FACING` | Hacia dónde mira la ventana de cada persiana, en grados (0 norte, 90 este, 180 sur, 270 oeste). Sirve para saber si le da el sol |
| `esphome/panel_helpers.h` → `COVER_LIGHT` | Qué luz ilumina la sala de esa ventana (-1 si ninguna) |
| `esphome/panel-8048s070.yaml` → `packages` | Una línea `c_<id>` por persiana: `cover_plan.yaml` si sale en el plano de la planta, `cover.yaml` si no |
| `esphome/panel-8048s070.yaml` → `on_boot` | Una línea `panel::cover_pos[i] = id(cpos_<id>); …` por persiana |
| `esphome/packages/lvgl-ui.yaml` → página *Persianas* | Una tarjeta `widgets/cover_card.yaml` por persiana |
| `esphome/tools/gen_plano.py` → `COVER_IDX` | id → índice |

### 6. Sensores

En `esphome/packages/ha-data.yaml` y `esphome/packages/dehumidifier.yaml`, cambia los ids de las entidades por
los tuyos: tiempo (`weather.forecast_casa`), consumo (`sensor.consumo_casa_potencia`, `_energia`, `_tension`) y
deshumidificador. Si no tienes deshumidificador, quita el paquete `dehumidifier` de `panel-8048s070.yaml` y la
página *Clima*. El límite del arco de consumo (3 kW) está en `lvgl-ui.yaml`, en la página *Métricas*.

### 7. El plano de tu casa

Edita `FLOORS` (plantas) y `FACADES` (fachadas) en `esphome/tools/gen_plano.py`. El formato está explicado en
los comentarios del propio archivo:

- **Plantas**, en metros: cada sala es uno o varios rectángulos, con su nombre y su luz. Se añaden los huecos de
  las puertas, las ventanas (en qué pared, entre qué medidas y qué persiana tienen), las lámparas, las luces
  exteriores y la escalera.
- **Fachadas**, en coordenadas libres (por ejemplo 100 unidades = 1 m): contorno y tejado como líneas, puertas,
  ventanas con su persiana y su luz, y luces exteriores. El generador las escala a la pantalla.

Lo más fácil es partir de un plano de la casa e ir copiando las medidas. Después:

```bash
pip install pillow
cd esphome
python3 tools/gen_plano.py --preview /tmp/plano     # genera el YAML y una vista previa PNG de cada vista
```

Revisa las imágenes y corrige hasta que diga `sin solapes`. Por último, en `esphome/panel_helpers.h`, pon el
nombre y la orientación de cada fachada en `FAC_NAME`, `FAC_DIR` y `FAC_SHORT`, en el mismo orden que `FACADES`.

Si tu casa tiene un solo piso, deja una sola planta en `FLOORS` y quita el botón *Piso 2* de la página *Plano*
en `lvgl-ui.yaml`.

### 8. La página de inicio

En `lvgl-ui.yaml`, página *Inicio*, están las tarjetas de las habitaciones (`room_*`) y los accesos rápidos.
Cambia los nombres y las entidades por los tuyos.

### 9. Compilar y grabar el panel

```bash
python3 -m venv .venv && .venv/bin/pip install esphome   # una sola vez
cd esphome
../.venv/bin/esphome compile panel-8048s070.yaml
../.venv/bin/esphome upload --device /dev/ttyUSB0 panel-8048s070.yaml   # la primera vez, por USB
../.venv/bin/esphome upload --device <IP del panel> panel-8048s070.yaml # después, por WiFi (OTA)
```

Si tras una actualización por WiFi el panel se reinicia antes de arrancar bien (por ejemplo, por un cargador
flojo), vuelve solo a la versión anterior. El log lo avisa con `OTA rollback detected`.

En Home Assistant, el panel aparece como **"Panel domótica"**. Al añadirlo, activa *Permitir que el dispositivo
realice acciones de Home Assistant*: sin eso, los botones no hacen nada.

### 10. Automatizaciones

1. Crea en HA un ayudante de tipo interruptor llamado `fora_da_casa` (Ajustes → Dispositivos y servicios →
   Ayudantes).
2. En `home-assistant/automations.yaml`, cambia las entidades de luces y persianas por las tuyas, y la
   orientación (`facing`) de cada persiana por la misma que pusiste en `COVER_FACING`.
3. En el aviso de consumo, cambia `notify.mobile_app_o_meu_mobil` por el servicio de notificación de tu móvil
   (aparece al instalar la app de Home Assistant), y el umbral si tu potencia contratada es otra.
4. Copia el contenido al `automations.yaml` de HA y recarga las automatizaciones.

`home-assistant/configuration-extra.yaml` tiene ajustes añadidos a mano al `configuration.yaml` de HA (por
ejemplo, ocultar la inclinación de un estor que solo se controla por posición). Es opcional.

### 11. (Opcional) Vigilante de IP de Tuya

Solo hace falta si no puedes reservar IP fijas en el router.

```bash
sudo mkdir -p /opt/tuya-ip-watch /etc/tuya-ip-watch && sudo chmod 700 /etc/tuya-ip-watch
sudo cp home-assistant/tuya-ip-watch/tuya_ip_watch.py /opt/tuya-ip-watch/
sudo cp home-assistant/tuya-ip-watch/tuya-ip-watch.service /etc/systemd/system/
```

En `/etc/tuya-ip-watch/` crea:
- `devices.privado.json`: `{"devices": {"<mac>": "<device_id>", ...}, "no_arp": []}`;
- `token`: un token de larga duración de HA (Perfil → Seguridad), con `chmod 600`.

Si la Raspberry no usa `wlan0`, cambia `IFACE` en el script. Después:
`sudo systemctl enable --now tuya-ip-watch`.

---

## Notas de Tuya Local

- Algunos perfiles de persiana de Tuya Local redondean la posición de 10 en 10 (`mapping: - step: 10`), así que
  un 25 % se queda en 20 %. Se puede quitar ese redondeo en
  `custom_components/tuya_local/devices/<perfil>.yaml`, pero una actualización de Tuya Local lo deshace.
- Algunos motores de persiana dejan de contestar a ARP y HA los marca "no disponible" aunque funcionan. El
  arreglo es una entrada ARP fija (`ip neigh replace <ip> lladdr <mac> dev wlan0 nud permanent`), que el
  vigilante de IP mantiene solo.

## Seguridad y privacidad

- **Todo funciona en la red local**: ni el panel ni Home Assistant necesitan la nube.
- La API entre el panel y HA va **cifrada**, y las actualizaciones OTA usan la misma clave.
- **Nunca se suben al repositorio** (están en `.gitignore`): `secrets.yaml` (WiFi y claves), los tokens de HA, los
  datos de ejecución de HA (`.storage/`, base de datos y logs) ni los archivos `*.privado.*` (IP, MAC y
  `device_id` de los aparatos).
- Para entrar desde fuera de casa, mejor una VPN (por ejemplo Tailscale o WireGuard) que abrir puertos en el router.

## Estructura del repositorio

```
esphome/
├── panel-8048s070.yaml     archivo principal: WiFi, API, OTA, selector de página y lista de aparatos
├── panel_helpers.h         C++: tabla de persianas, textos, gráficas, navegación, plano y cálculo del sol
├── secrets.yaml.example    plantilla de secrets.yaml
├── images/casa.png         imagen de la pantalla de reposo
├── tools/gen_plano.py      genera el plano (plantas y fachadas) a partir de las medidas de la casa
└── packages/
    ├── display.yaml        pantalla RGB y retroiluminación
    ├── touch.yaml          táctil GT911
    ├── fonts.yaml          fuentes e iconos Material Design
    ├── ha-data.yaml        datos que lee de HA: tiempo, consumo, sol, hora
    ├── panel-logic.yaml    detalle de persiana, reposo, vistas del plano, fase de "Fora da casa"
    ├── lvgl-ui.yaml        todas las páginas
    ├── dehumidifier.yaml   deshumidificador
    ├── light.yaml, cover.yaml, cover_plan.yaml   enlazan cada aparato de HA con sus elementos en pantalla
    ├── plano_gen.yaml      (generado) enlaza luces y persianas con el plano
    └── widgets/            tarjetas reutilizables y vistas del plano (generadas)
home-assistant/
├── docker-compose.yml      Home Assistant en Docker
├── automations.yaml        "Fora da casa" y aviso de consumo
├── configuration-extra.yaml ajustes añadidos a configuration.yaml
└── tuya-ip-watch/          vigilante de IP de los aparatos Tuya
carcasa/                    carcasa imprimible en 3D (STL + script que la genera)
docs/img/                   vistas previas del plano
```
