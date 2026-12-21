// Panel da casa para Home Assistant: a mesma interface que a pantalla ESP32 (esphome/packages/lvgl-ui.yaml),
// para velo no móbil. Tarxeta "custom:casa-panel-card" (dashboard "Panel", vista en modo panel).
// Páxinas: Inicio · Luces · Persianas · Clima · Cámaras · Métricas · Plano · Automatizacións · Depósito · Fotos
// e o detalle de cada persiana. O plano vén de plan.json (build_plan.py, a partir do plano xerado do ESP32).
// Paleta, luces, persianas e límites: bloque XERADO (build_plan.py) a partir dos mesmos ficheiros ca pantalla ESP32
const BASE = "/local/casa-panel/";
// >>> XERADO por build_plan.py desde esphome/palette.yaml, esphome/devices.yaml e o plano: non editar a man
// Paleta (C.amber = "#F5B841"…)
const C = {"bg": "#0E1116", "bg_rail": "#0A0D11", "bg_sleep": "#05070A", "bg_plan": "#161B22", "bg_tank": "#10141A", "card": "#171C24", "tile": "#1A2029", "tile_dead": "#13171D", "tile_press": "#222A35", "btn": "#262E3A", "btn_press": "#3A4555", "track": "#232A34", "black": "#000000", "wall": "#2B3340", "fixture": "#4A5260", "stairs": "#343D4A", "floor_line": "#4E5868", "plan_box": "#232A35", "slat": "#58626F", "frame_hi": "#9AA3B0", "glass": "#2B5070", "glass_on": "#E2B95A", "glass_dark": "#1D2733", "blind": "#6B7686", "white": "#FFFFFF", "text": "#F2F4F7", "text_strong": "#E6E8EB", "text_soft": "#C9CED6", "text_sec": "#B8BEC7", "text_dim": "#8A93A0", "text_off": "#6B7380", "amber": "#F5B841", "amber_soft": "#E8C060", "amber_bg": "#3D2E0F", "amber_bg_dim": "#1E1A10", "amber_ink": "#1C1606", "blue": "#7CC8FF", "blue_mid": "#4C9AD0", "blue_bg": "#16354A", "blue_chip": "#23405A", "blue_chip_open": "#1F4E6E", "orange": "#FF9F5A", "fuel": "#E0823A", "green": "#8BD17C", "red": "#FF6B6B", "red_flash": "#FF3B3B", "red_soft": "#FFB3B3", "red_bg": "#2A1618", "red_chip": "#4A2328", "red_ink": "#1A0E0F", "ha": "#41BDF5"};
// Luces: entidade por índice, índice por id (L.entrada) e se contan como interiores no resumo do plano
const LIGHTS = ["light.luz_sala_cocina", "light.luz_pasillo_habitacion", "light.luz_mesa_despacho", "light.luces_exterior", "light.luz_mesa_cocina", "light.luz_entrada"];
const L = {"sala_cocina": 0, "pasillo_hab": 1, "mesa_despacho": 2, "exterior": 3, "mesa_cocina": 4, "entrada": 5};
const LIGHT_INTERIOR = [true, true, true, false, true, true];
// Persianas: [entidade, nome, piso] por índice, índice por id (CV.dorm), orientación e luces que se ven pola ventá
const COVERS = [["cover.persiana_sala", "Salón", "PISO 1"], ["cover.estor_ventanal", "Ventanal", "PISO 1 · SALÓN"], ["cover.persiana_cocina", "Cociña", "PISO 1"], ["cover.persiana_despacho", "Estudo", "PISO 1"], ["cover.persiana_dormitorio", "Dormitorio", "PISO 1"], ["cover.persiana_pasillo", "Pasillo", "PISO 1"], ["cover.persiana_bano_blanco", "Baño", "PISO 1"], ["cover.persiana_habitacion_principal", "Hab. principal", "PISO 2"], ["cover.persiana_habitacion_1", "Hab. 1", "PISO 2"], ["cover.persiana_habitacion_2", "Hab. 2", "PISO 2"], ["cover.persiana_bano_arriba", "Baño arriba", "PISO 2"]];
const CV = {"sala": 0, "estor": 1, "cocina": 2, "despacho": 3, "dorm": 4, "pasillo": 5, "bano_blanco": 6, "principal": 7, "hab1": 8, "hab2": 9, "bano_arriba": 10};
const COVER_FACING = [90, 180, 90, 270, 270, 0, 270, 0, 180, 180, 90];
const COVER_LIGHT = [[0], [0], [0, 4], [2], [], [1], [], [], [], [], []];
// Persianas de cada vista do plano (0 piso 1, 1 piso 2, 2–5 fachadas)
const VIEW_COVERS = [[5, 6, 4, 3, 2, 0, 1], [7, 10, 8, 9], [1, 8, 9], [0, 2, 10], [5, 7], [6, 4, 3]];
// Fachadas en el orden en que gira ▶: nombre, orientación y nombre corto (de FACADES en gen_plano.py)
const FAC_NAME = ["Principal", "Lateral", "Traseira", "Lateral"], FAC_DIR = ["sur", "leste", "norte", "oeste"], FAC_SHORT = ["Sur", "Leste", "Norte", "Oeste"];
// Límites de consumo por defecto (W), se HA non ten input_number.consumo_maximo / consumo_aviso
const PW_MAX_W = 3450, PW_ALARM_W = 3300;
// <<< XERADO
const DH = "humidifier.deshumidificador";
// Zonas da calefacción REHAU (sensor.calefaccion_<id>_temperatura / _consigna)
const HEAT_ZONES = [["buardilla", "Buardilla"], ["bajo", "Bajo"], ["bano", "Baño"],
  ["sala_y_studio", "Sala y Studio"], ["despensa", "Despensa"], ["habitacion", "Habitación"]];
const PAGES = [
  ["home", "home-outline", "Inicio"], ["lights", "lightbulb-outline", "Luces"], ["covers", "window-shutter", "Persianas"],
  ["climate", "air-humidifier", "Clima"], ["cameras", "cctv", "Cámaras"], ["metrics", "chart-box-outline", "Métricas"],
  ["plan", "floor-plan", "Plano"], ["auto", "home-automation", "Automatizacións"], ["fuel", "storage-tank", "Depósito"],
  ["photos", "image-multiple", "Fotos"]];
const WX = { "sunny": "weather-sunny", "clear-night": "weather-night", "cloudy": "weather-cloudy", "rainy": "weather-rainy",
  "pouring": "weather-pouring", "fog": "weather-fog", "snowy": "weather-snowy", "snowy-rainy": "weather-snowy",
  "lightning": "weather-lightning", "lightning-rainy": "weather-lightning", "windy": "weather-windy",
  "windy-variant": "weather-windy" };
const MES = ["xan", "feb", "mar", "abr", "mai", "xuñ", "xul", "ago", "set", "out", "nov", "dec"];

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ic = (name, size, color) =>
  `<ha-icon icon="mdi:${name}" style="--mdc-icon-size:${size || 28}px;${color ? `color:${color};` : ""}"></ha-icon>`;
const comma = (s) => String(s).replace(".", ",");
const num = (v) => (isNaN(v) ? "--" : comma(v >= 100 ? v.toFixed(0) : v.toFixed(1)));

// ── Sol (fórmulas da NOAA, igual ca panel_helpers.h) ──
function sunAt(t, lat, lon) {
  const R = Math.PI / 180, n = t / 86400 + 2440587.5 - 2451545.0;
  const L = (280.46 + 0.9856474 * n) % 360, g = ((357.528 + 0.9856003 * n) % 360) * R;
  const lam = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * R, eps = (23.439 - 0.0000004 * n) * R;
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam)), dec = Math.asin(Math.sin(eps) * Math.sin(lam));
  const gmst = (18.697374558 + 24.06570982441908 * n) % 24, h = (gmst * 15 + lon) * R - ra, la = lat * R;
  const el = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(h)) / R;
  const az = (Math.atan2(-Math.sin(h), Math.tan(dec) * Math.cos(la) - Math.sin(la) * Math.cos(h)) / R + 360) % 360;
  return { az, el };
}
const angleDiff = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
const dirName = (f) => ["norte", "leste", "sur", "oeste"][Math.floor(((f + 45) % 360) / 90)];

const CSS = `
:host{display:block}
*{box-sizing:border-box}
.app{display:flex;min-height:calc(100vh - var(--header-height,56px));background:${C.bg};color:${C.text};
  font-family:Inter,system-ui,sans-serif;font-weight:500;-webkit-tap-highlight-color:transparent;user-select:none}
.rail{width:84px;flex:none;background:${C.bg_rail};display:flex;flex-direction:column;align-items:center;padding:16px 8px;gap:4px;
  position:sticky;top:0;height:calc(100vh - var(--header-height,56px))}
.clock{font-size:19px;font-weight:600;color:#fff;margin-bottom:12px}
.nav{width:68px;height:44px;border-radius:14px;display:flex;align-items:center;justify-content:center;color:${C.text_dim};cursor:pointer}
.nav.on{background:${C.tile_press};color:${C.amber}}
.main{flex:1;min-width:0;padding:20px 24px 24px}
.title{font-size:28px;font-weight:700;margin:0}
.sub{font-size:15px;color:${C.text_sec}}
.small{font-size:15px}
.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.head{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.head .sp{flex:1}
.hbtns{display:flex;gap:8px}
.card{background:${C.card};border-radius:14px;padding:16px;position:relative}
.btn{background:${C.btn};border:0;border-radius:8px;color:${C.text};font:inherit;font-size:15px;padding:12px 16px;cursor:pointer}
.btn:active,.press:active{filter:brightness(1.3)}
.grid{display:grid;gap:12px}
.g2{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
.g3{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
.room{background:${C.tile};border-radius:10px;padding:14px;height:112px;display:flex;flex-direction:column;justify-content:space-between;
  color:${C.text_dim};cursor:pointer;position:relative}
.room.lit{background:${C.amber_bg};color:${C.amber}}
.room .n{color:${C.text};font-size:19px;font-weight:600;margin-left:8px}
.chips{display:flex;justify-content:space-between;gap:8px}
.chip{background:${C.btn};border-radius:18px;height:36px;min-width:92px;display:flex;align-items:center;gap:6px;padding:0 10px;color:#fff;font-size:15px;cursor:pointer}
.chip.lit{background:${C.amber};color:${C.amber_ink}}
.act{background:${C.tile};border-radius:16px;padding:10px;height:104px;display:flex;flex-direction:column;justify-content:space-between;color:${C.text_soft};cursor:pointer}
.act.lit{background:${C.amber_bg};color:${C.amber}}
.act .l{color:${C.text};font-size:15px;line-height:1.2}
.tile{background:${C.tile};border-radius:18px;padding:22px;height:180px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;color:${C.text}}
.tile.lit{background:${C.amber};color:${C.amber_ink}}
.tile .l{font-size:28px;font-weight:700;line-height:1.1}
.cov{background:${C.card};border-radius:14px;padding:12px;height:112px;display:flex;flex-direction:column;cursor:pointer}
.cov .n{font-size:19px;font-weight:600;color:#fff}.cov .p{font-size:19px;font-weight:600;color:${C.blue}}
.trio{display:flex;gap:7px;margin-top:auto}
.trio>div{flex:1;background:${C.btn};border-radius:8px;height:40px;display:flex;align-items:center;justify-content:center;cursor:pointer}
.lab{font-size:15px;color:${C.text_sec};margin:14px 0 6px}
.seg{display:flex;gap:12px;flex:1}
.seg>div{flex:1;background:${C.tile};border-radius:16px;height:52px;display:flex;align-items:center;justify-content:center;font-size:19px;color:${C.text_soft};cursor:pointer}
.seg>div.on{background:${C.blue_bg};color:${C.blue}}
.box{background:${C.tile};border-radius:16px;padding:16px;height:140px;display:flex;flex-direction:column;justify-content:space-between;position:relative}
.big{font-size:40px;font-weight:600}
.tr{position:absolute;top:12px;right:12px}
.overlay{position:fixed;inset:0;background:rgba(0,0,0,.7);display:flex;align-items:center;justify-content:center;z-index:10;padding:16px}
.modal{background:${C.card};border-radius:22px;padding:24px;width:min(560px,100%);text-align:center}
.modal.alarm{background:${C.red_bg};border:3px solid ${C.red}}
.mbtn{border:0;border-radius:16px;height:60px;font:inherit;font-size:19px;cursor:pointer;flex:1}
.round{width:96px;height:96px;border-radius:48px;background:${C.tile};display:flex;align-items:center;justify-content:center;cursor:pointer}
.planwrap{position:relative;width:100%;overflow:hidden}
.plan{position:absolute;left:0;top:0;width:606px;height:468px;transform-origin:0 0}
.pn{position:absolute}
.pl{position:absolute;white-space:nowrap;line-height:1.2}
.click{cursor:pointer}
.planrow{display:flex;align-items:flex-start;gap:10px}
.plancol{display:flex;flex-direction:column;gap:10px;width:76px;flex:none}
.sumcard{padding:12px 0;display:flex;flex-direction:column;gap:14px}
.tabs{display:flex;gap:8px;flex-wrap:wrap}
.tabs>div{background:${C.tile};border-radius:14px;padding:10px 16px;font-size:15px;color:${C.text_soft};cursor:pointer}
.tabs>div.on{background:${C.tile_press};color:${C.amber}}
.fac{display:flex;justify-content:space-between;margin-bottom:8px}
.fac>div{background:${C.tile};border-radius:19px;padding:8px 14px;font-size:15px;display:flex;align-items:center;gap:4px;cursor:pointer}
.phase{background:${C.card};border-radius:14px;padding:14px;border:2px solid ${C.card}}
.phase.on{border-color:${C.amber}}
.sw{width:96px;height:52px;border-radius:26px;background:${C.btn};position:relative;cursor:pointer;flex:none}
.sw::after{content:"";position:absolute;top:4px;left:4px;width:44px;height:44px;border-radius:22px;background:${C.text};transition:left .2s}
.sw.on{background:${C.amber}}.sw.on::after{left:48px}
.tank{width:150px;height:276px;margin:0 auto;border:3px solid ${C.text_dim};border-radius:28px;background:${C.bg_tank};position:relative;overflow:hidden}
.fill{position:absolute;left:0;right:0;bottom:0}
.bars{display:flex;justify-content:space-between;align-items:flex-end;margin-top:8px}
.bars>div{width:14%;text-align:center;font-size:13px}
.bar{width:28px;margin:4px auto;border-radius:4px;background:${C.fuel}}
.window{width:110px;height:368px;border:4px solid ${C.text_sec};border-radius:6px;background:${C.glass};position:relative;overflow:hidden;touch-action:none;cursor:ns-resize;flex:none}
.window.lit{background:${C.glass_on}}
.blind{position:absolute;left:0;right:0;top:0;background:repeating-linear-gradient(${C.blind} 0 10px,${C.slat} 10px 12px);border-bottom:6px solid ${C.frame_hi}}
.presets{display:flex;flex-direction:column;gap:10px;width:72px}
.presets>div{flex:1;background:${C.btn};border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:15px;cursor:pointer}
.photo{background:${C.bg};border-radius:12px;overflow:hidden;aspect-ratio:5/3;display:flex;align-items:center;justify-content:center}
.photo img{max-width:100%;max-height:100%;object-fit:contain}
@media (max-width:719px){
  .app{flex-direction:column}
  .rail{position:fixed;bottom:0;left:0;right:0;top:auto;width:auto;height:64px;flex-direction:row;padding:6px;overflow-x:auto;z-index:5;
    padding-bottom:calc(6px + env(safe-area-inset-bottom))}
  .clock{display:none}
  .rail{justify-content:space-between;gap:0;padding-left:4px;padding-right:4px}
  .nav{width:36px;height:48px;flex:none;border-radius:12px}
  .nav ha-icon{--mdc-icon-size:24px!important}
  .planrow{flex-direction:column-reverse;align-items:stretch}
  .planrow>div:last-child{width:100%}
  .plancol{flex-direction:row;width:auto}
  .sumcard{flex:1;flex-direction:row;justify-content:space-around;align-items:center}
  .plancol .act{width:96px;flex:none}
  .hbtns{width:100%}
  .hbtns .btn{flex:1;padding:12px 4px}
  .seg>div{font-size:16px;text-align:center;padding:0 6px}
  .main{padding:16px 16px 96px}
  .tile{height:130px;padding:16px}.tile .l{font-size:22px}
}`;

class CasaPanelCard extends HTMLElement {
  setConfig(config) { this._config = config || {}; }
  getCardSize() { return 12; }

  constructor() {
    super();
    this._page = "home";
    this._detail = -1;
    this._back = "covers";
    this._planView = 0;
    this._fac = 0;
    this._photo = 0;
    this._modal = null;
    this._dhEdit = 50;
    this._drag = null;
    this._spark = {};
    this._pwArmed = true;
    this._tankAlarm = false;
  }

  connectedCallback() {
    this._timer = setInterval(() => this._tick(), 2000);
    this._ro = new ResizeObserver(() => this._fitPlan());
  }
  disconnectedCallback() {
    clearInterval(this._timer);
    if (this._ro) this._ro.disconnect();
  }

  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    if (first) this._build();
    this._alarms();
    // Repíntase a páxina só se cambiou algunha das entidades que mostra
    const sig = this._watch().map((e) => h.states[e]).concat([this._page]);
    if (!this._sig || sig.some((s, i) => s !== this._sig[i])) {
      this._sig = sig;
      this._render();
    }
  }

  _build() {
    if (!document.getElementById("casa-inter")) {
      const l = document.createElement("link");
      l.id = "casa-inter";
      l.rel = "stylesheet";
      l.href = "https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700&display=swap";
      document.head.appendChild(l);
    }
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="app"><div class="rail"></div><div class="main"></div></div><div class="ov"></div>`;
    this._rail = this.shadowRoot.querySelector(".rail");
    this._main = this.shadowRoot.querySelector(".main");
    this._ov = this.shadowRoot.querySelector(".ov");
    this.shadowRoot.addEventListener("click", (e) => this._click(e));
    fetch(BASE + "plan.json?v=" + Date.now()).then((r) => r.json()).then((p) => { this._plan = p; this._render(); });
  }

  // Entidades que se ven na páxina actual
  _watch() {
    const g = { home: [...LIGHTS, ...COVERS.map((c) => c[0]), "weather.forecast_casa", "sensor.consumo_casa_potencia"],
      lights: LIGHTS, covers: COVERS.map((c) => c[0]),
      climate: [DH, "sensor.deshumidificador_humedad", "binary_sensor.deshumidificador_deposito",
        "binary_sensor.deshumidificador_problema", "select.deshumidificador_fan_speed",
        "binary_sensor.calefaccion_conectada", "sensor.calefaccion_temperatura_exterior",
        ...HEAT_ZONES.flatMap((z) => [`sensor.calefaccion_${z[0]}_temperatura`, `sensor.calefaccion_${z[0]}_consigna`])],
      cameras: ["sensor.camara_movil_zona", "sensor.camara_movil_battery_level", "binary_sensor.camara_movil_cargando"],
      metrics: ["weather.forecast_casa", "sensor.consumo_casa_potencia", "sensor.consumo_casa_tension",
        "sensor.consumo_casa_energia", "sun.sun", "input_number.consumo_maximo"],
      plan: [...LIGHTS, ...COVERS.map((c) => c[0])],
      auto: ["input_boolean.fora_da_casa", "sun.sun"],
      fuel: ["sensor.gasoil_nivel", "sensor.gasoil_litros", "input_number.gasoil_capacidade", "sensor.gasoil_altura",
        "sensor.gasoil_consumo_da_semana", "sensor.gasoil_media_semanal", "sensor.gasoil_dias_restantes",
        "sensor.tanque_gasoil_estado", "sensor.gasoil_consumido", "sensor.gasoil_historial_semanal"],
      photos: ["sensor.fotos_panel"],
      detail: [...LIGHTS, ...COVERS.map((c) => c[0]), "weather.forecast_casa"] };
    return g[this._page] || [];
  }

  _st(e) { return this._hass.states[e]; }
  _s(e) { const s = this._st(e); return s ? s.state : "unavailable"; }
  _n(e) { const v = parseFloat(this._s(e)); return isNaN(v) ? NaN : v; }
  // Límites de consumo (W): os de HA (input_number.consumo_maximo / consumo_aviso) ou os por defecto do bloque xerado.
  // Como no panel: ámbar desde a metade, vermello desde o 80 % e o aviso rearma 300 W por debaixo.
  _pw() {
    const max = this._n("input_number.consumo_maximo"), alarm = this._n("input_number.consumo_aviso");
    const m = max > 0 ? max : PW_MAX_W, a = alarm > 0 ? alarm : PW_ALARM_W;
    return { max: m, alarm: a, rearm: a - 300, amber: m * 0.5, red: m * 0.8 };
  }
  _a(e, a) { const s = this._st(e); return s ? s.attributes[a] : undefined; }
  _on(e) { return this._s(e) === "on"; }
  _call(d, s, data) { this._hass.callService(d, s, data); }
  _pos(i) {
    const s = this._st(COVERS[i][0]);
    const p = s ? parseFloat(s.attributes.current_position) : NaN;
    return isNaN(p) ? NaN : p;
  }
  _pct(i) {
    if (this._s(COVERS[i][0]) === "unavailable") return "Sen conexión";
    const p = this._pos(i);
    return isNaN(p) ? "--" : `${p.toFixed(0)}%`;
  }
  _stateText(i) {
    const st = this._s(COVERS[i][0]);
    if (st === "unavailable") return "Sen conexión";
    if (st === "opening") return "Subindo";
    if (st === "closing") return "Baixando";
    const p = this._pos(i);
    if (isNaN(p)) return st === "closed" ? "Pechada" : st === "open" ? "Aberta" : "Descoñecido";
    if (p <= 1) return "Pechada";
    if (p >= 99) return "Aberta";
    return `Aberta ao ${p.toFixed(0)} %`;
  }

  // ── Clics: data-a="acción:argumento" ──
  _click(e) {
    const el = e.composedPath().find((n) => n.dataset && n.dataset.a);
    if (!el) return;
    e.stopPropagation();
    const [a, x, y] = el.dataset.a.split("|");
    const allL = { entity_id: LIGHTS };
    switch (a) {
      case "page": this._page = x; this._render(); this._main.scrollTop = 0; window.scrollTo(0, 0); break;
      case "toggle": this._call(x.split(".")[0], "toggle", { entity_id: x }); break;
      case "lights_on": this._call("light", "turn_on", allL); break;
      case "lights_off": this._call("light", "turn_off", allL); break;
      case "cover": this._call("cover", x + "_cover", { entity_id: y || "all" }); break;
      case "pos": this._call("cover", "set_cover_position", { entity_id: COVERS[this._detail][0], position: +x }); break;
      case "detail": this._back = this._page; this._detail = +x; this._page = "detail"; this._render(); window.scrollTo(0, 0); break;
      case "back": this._page = this._back; this._render(); break;
      case "dh_power":
        if (this._on("binary_sensor.deshumidificador_deposito") && this._s(DH) !== "on") this._modal = "tank";
        else this._call("humidifier", "toggle", { entity_id: DH });
        this._renderModal(); break;
      case "dh_menu": { const t = this._a(DH, "humidity"); this._dhEdit = t ? Math.round(t) : 50; this._modal = "dh"; this._renderModal(); break; }
      case "dh_edit": this._dhEdit = Math.min(80, Math.max(30, x === "-" ? this._dhEdit - 5 : x === "+" ? this._dhEdit + 5 : +x)); this._renderModal(); break;
      case "dh_save":
        if (this._a(DH, "mode") === "continuous") this._call("humidifier", "set_mode", { entity_id: DH, mode: "normal" });
        this._call("humidifier", "set_humidity", { entity_id: DH, humidity: this._dhEdit });
        this._modal = null; this._renderModal(); break;
      case "dh_mode": this._call("humidifier", "set_mode", { entity_id: DH, mode: x }); break;
      case "clima_tab": this._climTab = x; this._render(); break;
      case "dh_fan": this._call("select", "select_option", { entity_id: "select.deshumidificador_fan_speed", option: x }); break;
      case "close": this._modal = null; this._renderModal(); break;
      case "cam_lugar": this._call("input_select", "select_next", { entity_id: "input_select.camara_movil_lugar", cycle: true }); break;
      case "away": this._call("input_boolean", "toggle", { entity_id: "input_boolean.fora_da_casa" }); break;
      case "planview": this._planView = +x; this._render(); break;
      case "fac": this._fac = (((this._fac + +x) % 4) + 4) % 4; this._render(); break;
      case "photo": this._photo += +x; this._photoAuto = Date.now(); this._render(); break;
    }
  }

  // Avisos a pantalla completa, como no panel: depósito do deshumidificador cheo e consumo alto
  _alarms() {
    const tank = this._on("binary_sensor.deshumidificador_deposito");
    if (tank && !this._tankAlarm && this._modal == null) { this._modal = "tank"; this._renderModal(); }
    this._tankAlarm = tank;
    const kw = this._n("sensor.consumo_casa_potencia");
    const pw = this._pw();
    if (!isNaN(kw) && kw * 1000 >= pw.alarm && this._pwArmed) { this._pwArmed = false; this._pwKw = kw; this._modal = "power"; this._renderModal(); }
    if (!isNaN(kw) && kw * 1000 < pw.rearm && !this._pwArmed) { this._pwArmed = true; if (this._modal === "power") { this._modal = null; this._renderModal(); } }
  }

  _tick() {
    if (!this._hass) return;
    const c = this.shadowRoot.querySelector(".clock");
    if (c) c.textContent = new Date().toLocaleTimeString("gl-ES", { hour: "2-digit", minute: "2-digit" });
    if (this._page === "cameras") this._camLoad();
    if (this._page === "photos" && Date.now() - (this._photoAuto || 0) > 20000) {
      this._photoAuto = Date.now();
      this._photo++;
      this._render();
    }
  }

  _render() {
    if (!this._hass || !this._main) return;
    const cur = this._page === "detail" ? "covers" : this._page;
    this._rail.innerHTML = `<div class="clock">${new Date().toLocaleTimeString("gl-ES", { hour: "2-digit", minute: "2-digit" })}</div>` +
      PAGES.map(([k, i, t]) => `<div class="nav ${k === cur ? "on" : ""}" title="${t}" data-a="page|${k}">${ic(i, 28)}</div>`).join("");
    if (this._drag) return;
    const f = this["_p_" + this._page];
    this._main.innerHTML = f ? f.call(this) : "";
    if (this._page === "plan") this._fitPlan();
    if (this._page === "metrics") this._loadSparks();
    if (this._page === "cameras") this._camLoad();
    if (this._page === "detail") this._bindWindow();
  }

  _renderModal() {
    let h = "";
    if (this._modal === "tank") {
      h = `<div class="modal alarm">${ic("water-alert", 48, C.red)}<div class="title" style="margin:12px 0">Depósito cheo</div>
        <div style="font-size:19px;color:${C.text_strong};margin-bottom:28px">Baleira o depósito do deshumidificador.</div>
        <div class="row" style="justify-content:center"><button class="mbtn" style="max-width:220px;background:${C.red};color:${C.red_ink}" data-a="close">Entendido</button></div></div>`;
    } else if (this._modal === "power") {
      h = `<div class="modal alarm">${ic("flash-alert-outline", 48, C.red)}<div class="title" style="margin:12px 0">Consumo moi alto: ${Math.round(this._pwKw * 1000)} W</div>
        <div style="font-size:19px;color:${C.text_strong};margin-bottom:28px">O máximo da casa son ${Math.round(this._pw().max)} W: poden saltar os plomos. Apaga algún aparato.</div>
        <div class="row" style="justify-content:center"><button class="mbtn" style="max-width:220px;background:${C.red};color:${C.red_ink}" data-a="close">Entendido</button></div></div>`;
    } else if (this._modal === "dh") {
      const v = this._dhEdit;
      h = `<div class="modal"><div class="title">Humidade obxectivo</div><div class="sub" style="margin:6px 0 20px">De 30 a 80 %, de 5 en 5</div>
        <div class="row" style="justify-content:space-between;flex-wrap:nowrap"><div class="round" data-a="dh_edit|-">${ic("minus", 48)}</div>
        <div class="big" style="color:${C.blue}">${v} %</div><div class="round" data-a="dh_edit|+">${ic("plus", 48)}</div></div>
        <div class="seg" style="margin:24px 0">${[40, 45, 50, 55, 60].map((p) => `<div class="${p === v ? "on" : ""}" style="background:${p === v ? C.blue_bg : C.btn}" data-a="dh_edit|${p}">${p} %</div>`).join("")}</div>
        <div class="row" style="flex-wrap:nowrap;gap:24px"><button class="mbtn" style="background:${C.btn};color:${C.text}" data-a="close">Cancelar</button>
        <button class="mbtn" style="background:${C.blue};color:${C.bg}" data-a="dh_save">Gardar</button></div></div>`;
    }
    this._ov.innerHTML = h ? `<div class="overlay">${h}</div>` : "";
  }

  // ───────── INICIO ─────────
  _p_home() {
    const now = new Date(), hr = now.getHours();
    const greet = hr >= 6 && hr < 13 ? "Bos días" : hr >= 13 && hr < 21 ? "Boas tardes" : "Boas noites";
    const DAYS = ["domingo", "luns", "martes", "mércores", "xoves", "venres", "sábado"];
    const MONTHS = ["xaneiro", "febreiro", "marzo", "abril", "maio", "xuño", "xullo", "agosto", "setembro", "outubro", "novembro", "decembro"];
    const date = `${DAYS[now.getDay()]}, ${now.getDate()} de ${MONTHS[now.getMonth()]}`;
    const w = "weather.forecast_casa", t = this._a(w, "temperature"), hu = this._a(w, "humidity");
    const kw = this._n("sensor.consumo_casa_potencia");
    const chip = (i, icon) => `<div class="chip" data-a="detail|${i}">${ic(icon, 20, C.blue)}${this._pct(i)}</div>`;
    const room = (icon, name, light, chips, coverIdx) => {
      const lit = light != null && this._on(LIGHTS[light]);
      const act = light != null ? `toggle|${LIGHTS[light]}` : `detail|${coverIdx}`;
      return `<div class="room ${lit ? "lit" : ""}" data-a="${act}"><div class="row">${ic(icon)}<span class="n">${name}</span>
        ${light != null ? `<span style="margin-left:auto">${ic(light === L.mesa_despacho ? "desk-lamp" : "ceiling-light")}</span>` : ""}</div>
        <div class="chips">${chips}</div></div>`;
    };
    const mesa = this._on(LIGHTS[L.mesa_cocina]);
    const action = (icon, label, a, lit, color) =>
      `<div class="act ${lit ? "lit" : ""}" data-a="${a}">${ic(icon, 28, color)}<div class="l">${label}</div></div>`;
    return `<div class="head"><div><div class="title">${greet}</div><div class="sub" style="margin-top:6px">${esc(date)}</div></div><div class="sp"></div>
      <div class="card row" style="padding:12px 16px;gap:12px">${ic(WX[this._s(w)] || "weather-partly-cloudy", 28, "#fff")}
        <div><div style="font-size:28px;font-weight:700;line-height:1">${t != null ? comma(Math.round(t)) + "°" : "--°"}</div>
        <div class="small" style="color:${C.blue}">${hu != null ? Math.round(hu) + "%" : "--%"}</div></div>
        <div style="margin-left:16px">${ic("lightning-bolt", 20, C.amber)}</div><div style="font-size:19px;font-weight:600">${isNaN(kw) ? "--" : Math.round(kw * 1000)} W</div></div></div>
      <div class="grid g3">
        ${room("sofa-outline", "Salón", null, chip(CV.sala, "window-shutter") + chip(CV.estor, "roller-shade"), CV.sala)}
        ${room("stove", "Cociña", L.sala_cocina, chip(CV.cocina, "window-shutter") +
          `<div class="chip ${mesa ? "lit" : ""}" data-a="toggle|${LIGHTS[L.mesa_cocina]}">${ic("desk-lamp", 20)}Mesa</div>`)}
        ${room("desk", "Estudo", L.mesa_despacho, chip(CV.despacho, "window-shutter"))}
        ${room("bed-outline", "Dormitorio", null, chip(CV.dorm, "window-shutter"), CV.dorm)}
        ${room("door-open", "Pasillo", L.pasillo_hab, chip(CV.pasillo, "window-shutter"))}
        ${room("shower-head", "Baño", null, chip(CV.bano_blanco, "window-shutter"), CV.bano_blanco)}
      </div>
      <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(104px,1fr));margin-top:12px">
        ${action("outdoor-lamp", "Luces exteriores", `toggle|${LIGHTS[L.exterior]}`, this._on(LIGHTS[L.exterior]))}
        ${action("coach-lamp", "Luz da entrada", `toggle|${LIGHTS[L.entrada]}`, this._on(LIGHTS[L.entrada]))}
        ${action("lightbulb-group-off-outline", "Apagar luces", "lights_off")}
        ${action("arrow-collapse-up", "Subir persianas", "cover|open", false, C.blue)}
        ${action("stop", "Parar persianas", "cover|stop", false, C.blue)}
        ${action("arrow-collapse-down", "Baixar persianas", "cover|close", false, C.blue)}
      </div>`;
  }

  // ───────── LUCES ─────────
  _p_lights() {
    const tiles = [[L.sala_cocina, "Salón · Cociña", "ceiling-light"], [L.mesa_cocina, "Mesa da cociña", "desk-lamp"],
      [L.pasillo_hab, "Pasillo", "ceiling-light"], [L.mesa_despacho, "Mesa do estudo", "desk-lamp"], [L.entrada, "Entrada", "coach-lamp"],
      [L.exterior, "Exterior", "outdoor-lamp"]];
    return `<div class="head"><div class="title">Luces</div><div class="sp"></div>
      <div class="hbtns"><button class="btn" data-a="lights_on">Acender todas</button><button class="btn" data-a="lights_off">Apagar todas</button></div></div>
      <div class="grid g2">${tiles.map(([i, n, icon]) => `<div class="tile ${this._on(LIGHTS[i]) ? "lit" : ""}" data-a="toggle|${LIGHTS[i]}">
        ${ic(icon, 48)}<div class="l">${n}</div></div>`).join("")}</div>`;
  }

  // ───────── PERSIANAS ─────────
  _p_covers() {
    const card = (i) => `<div class="cov" data-a="detail|${i}"><div class="n">${COVERS[i][1]}</div><div class="p">${this._pct(i)}</div>
      <div class="trio"><div data-a="cover|open|${COVERS[i][0]}">${ic("chevron-up", 20)}</div><div data-a="cover|stop|${COVERS[i][0]}">${ic("stop", 20)}</div>
      <div data-a="cover|close|${COVERS[i][0]}">${ic("chevron-down", 20)}</div></div></div>`;
    return `<div class="head"><div class="title">Persianas</div><div class="sp"></div>
      <div class="hbtns"><button class="btn" data-a="cover|open">Subir todas</button><button class="btn" data-a="cover|stop">Parar todas</button>
      <button class="btn" data-a="cover|close">Baixar todas</button></div></div>
      <div class="lab">PISO 1</div><div class="grid g2">${[CV.estor, CV.sala, CV.cocina, CV.bano_blanco, CV.pasillo, CV.dorm, CV.despacho].map(card).join("")}</div>
      <div class="lab">PISO 2</div><div class="grid g2">${[CV.hab2, CV.hab1, CV.principal, CV.bano_arriba].map(card).join("")}</div>`;
  }

  // ───────── DETALLE DE PERSIANA ─────────
  _p_detail() {
    const i = this._detail, p = this._pos(i);
    const lit = COVER_LIGHT[i].some((l) => this._on(LIGHTS[l]));
    return `<div class="head"><button class="btn" style="width:52px;height:52px;border-radius:26px;padding:0" data-a="back">${ic("chevron-left", 28)}</button>
      <div><div class="sub">${COVERS[i][2]}</div><div class="title">${COVERS[i][1]}</div></div></div>
      <div class="row" style="align-items:flex-start;gap:20px;flex-wrap:wrap">
        <div class="row" style="gap:10px;align-items:stretch;flex-wrap:nowrap">
          <div class="window ${lit ? "lit" : ""}" id="win">
            <div style="position:absolute;left:50%;top:0;bottom:0;width:4px;margin-left:-2px;background:${C.text_sec}"></div>
            <div style="position:absolute;top:50%;left:0;right:0;height:4px;margin-top:-2px;background:${C.text_sec}"></div>
            <div class="blind" id="blind" style="height:${this._blindH(p)}px"></div></div>
          <div class="presets">${[100, 75, 25, 0].map((v) => `<div data-a="pos|${v}">${v}%</div>`).join("")}</div>
        </div>
        <div style="flex:1;min-width:260px">
          <div class="title" id="cdstate">${this._stateText(i)}</div><div class="sub" style="margin:6px 0 14px">${isNaN(p) ? "" : `Posición: ${p.toFixed(0)} %`}</div>
          <div class="seg">${[["open", "chevron-up"], ["stop", "stop"], ["close", "chevron-down"]].map(([a, icon]) =>
            `<div style="background:${C.btn};height:72px" data-a="cover|${a}|${COVERS[i][0]}">${ic(icon, 28)}</div>`).join("")}</div>
          ${this._sunCard(i)}
        </div></div>`;
  }
  _blindH(p) { return isNaN(p) ? 360 : Math.round(10 + 350 * (100 - Math.min(100, Math.max(0, p))) / 100); }
  _bindWindow() {
    const win = this.shadowRoot.querySelector("#win"), blind = this.shadowRoot.querySelector("#blind");
    if (!win) return;
    const val = (e) => { const r = win.getBoundingClientRect(); return Math.round(100 - Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)) * 100); };
    win.onpointerdown = (e) => { this._drag = val(e); win.setPointerCapture(e.pointerId); blind.style.height = this._blindH(this._drag) + "px"; };
    win.onpointermove = (e) => { if (this._drag == null) return; this._drag = val(e); blind.style.height = this._blindH(this._drag) + "px";
      this.shadowRoot.querySelector("#cdstate").textContent = `${this._drag} %`; };
    win.onpointerup = () => { if (this._drag == null) return;
      this._call("cover", "set_cover_position", { entity_id: COVERS[this._detail][0], position: this._drag }); this._drag = null; };
  }
  _sunCard(i) {
    const lat = this._hass.config.latitude, lon = this._hass.config.longitude, facing = COVER_FACING[i];
    const now = Date.now() / 1000, clouds = parseFloat(this._a("weather.forecast_casa", "cloud_coverage"));
    const on = (t) => { const s = sunAt(t, lat, lon); return s.el > 2 && angleDiff(s.az, facing) < 85; };
    const s = sunAt(now, lat, lon), isOn = on(now);
    let icon, title, color;
    if (s.el < -0.83) [icon, title, color] = ["weather-night", "É de noite", C.text_dim];
    else if (!isOn) [icon, title, color] = ["white-balance-sunny", "Non lle dá o sol agora", C.text_sec];
    else if (clouds >= 80) [icon, title, color] = ["weather-cloudy", "Sol tapado polas nubes", C.text_soft];
    else if (clouds >= 50) [icon, title, color] = ["weather-partly-cloudy", "Dálle o sol a ratos", C.amber_soft];
    else [icon, title, color] = ["weather-sunny", "Dálle o sol agora", C.amber];
    let next = isOn ? "" : "Nesta época non lle dá o sol";
    const hm = (t) => new Date(t * 1000).toLocaleTimeString("gl-ES", { hour: "2-digit", minute: "2-digit" });
    for (let t = now + 600; t <= now + 86400; t += 600) {
      if (on(t) === isOn) continue;
      const same = new Date(t * 1000).getDate() === new Date().getDate();
      next = isOn ? `Dálle ata as ${hm(t)}, máis ou menos` : same ? `Daralle a partir das ${hm(t)}` : `Hoxe xa non. Mañá desde as ${hm(t)}`;
      break;
    }
    const line = (ico, txt) => `<div class="row" style="margin-top:8px;flex-wrap:nowrap">${ic(ico, 20, C.text_dim)}<span class="small" style="color:${C.text_soft}">${txt}</span></div>`;
    return `<div class="card" style="margin-top:16px"><div class="row" style="flex-wrap:nowrap">${ic(icon, 48, color)}<div>
      <div class="small" style="color:${C.text_dim}">SOL NESTA VENTÁ</div><div style="font-size:19px;font-weight:600">${title}</div></div></div>
      <div style="height:1px;background:${C.btn};margin:12px 0 4px"></div>
      ${line("compass-outline", `Fachada ${dirName(facing)} (${facing}°)`)}
      ${line("white-balance-sunny", s.el < -0.83 ? "Sol baixo o horizonte" : `Sol ao ${dirName(Math.round(s.az))} (${s.az.toFixed(0)}°), altura ${s.el.toFixed(0)}°`)}
      ${line("weather-cloudy", `Nubes: ${isNaN(clouds) ? "--" : clouds.toFixed(0) + " %"}`)}
      <div class="small" style="color:${C.amber};margin-top:12px">${next}</div></div>`;
  }

  // ───────── CLIMA ─────────
  _p_climate() {
    const st = this._s(DH), mode = this._a(DH, "mode"), tank = this._on("binary_sensor.deshumidificador_deposito");
    let status = st === "on" ? (mode === "continuous" ? "Acendido · seca sen parar" : "Acendido · seca ata o obxectivo") : st === "off" ? "Apagado" : "Sen conexión";
    if (this._on("binary_sensor.deshumidificador_problema")) status += " · avaría";
    if (tank) status += " · depósito cheo, non seca";
    const hum = this._n("sensor.deshumidificador_humedad"), cur = isNaN(hum) ? this._a(DH, "current_humidity") : hum;
    const target = this._a(DH, "humidity"), fan = this._s("select.deshumidificador_fan_speed");
    const tc = tank ? C.red : C.green;
    const tab = this._climTab || "hc";
    const tabs = `<div class="seg" style="max-width:420px;margin-left:auto">
      <div class="${tab === "hc" ? "on" : ""}" data-a="clima_tab|hc">Calefacción</div>
      <div class="${tab === "dh" ? "on" : ""}" data-a="clima_tab|dh">Deshumidificador</div></div>`;
    if (tab === "hc") return `<div class="head" style="flex-wrap:wrap;gap:12px"><div class="title">Clima</div>${tabs}</div>${this._heating()}`;
    return `<div class="head" style="flex-wrap:wrap;gap:12px"><div class="title">Clima</div>${tabs}</div>
      <div class="card" style="padding:20px">
        <div class="row" style="flex-wrap:nowrap">${ic("air-humidifier", 48, C.blue)}<div style="flex:1;margin-left:8px">
          <div class="title">Deshumidificador</div><div class="sub">${status}</div></div></div>
        <div class="act ${st === "on" ? "lit" : ""}" style="height:60px;flex-direction:row;align-items:center;gap:12px;padding:0 18px;margin:14px 0;font-size:19px" data-a="dh_power">
          ${ic("power", 28)}${st === "on" ? "Apagar" : "Acender"}</div>
        <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(150px,1fr))">
          <div class="box"><div class="sub">Humidade agora</div><div class="big">${cur != null && !isNaN(cur) ? Math.round(cur) + " %" : "--"}</div></div>
          <div class="box press" style="cursor:pointer" data-a="dh_menu"><div class="sub">Obxectivo</div><div class="tr">${ic("pencil", 20, C.blue)}</div>
            <div class="big" style="color:${C.blue}">${target != null ? Math.round(target) + " %" : "--"}</div></div>
          <div class="box"><div class="sub">Depósito</div><div class="tr">${ic("water-alert", 20, tc)}</div>
            <div class="big" style="color:${tc}">${tank ? "Cheo" : "OK"}</div><div class="small" style="color:${C.red_soft}">${tank ? "Baléirao para acendelo" : ""}</div></div>
        </div>
        <div class="row" style="margin-top:16px;flex-wrap:nowrap"><div style="width:110px;font-size:19px">Modo</div><div class="seg">
          <div class="${mode === "normal" ? "on" : ""}" data-a="dh_mode|normal">Ata o obxectivo</div><div class="${mode === "continuous" ? "on" : ""}" data-a="dh_mode|continuous">Sen parar</div></div></div>
        <div class="row" style="margin-top:12px;flex-wrap:nowrap"><div style="width:110px;font-size:19px">Velocidade</div><div class="seg">
          <div class="${fan === "Low" ? "on" : ""}" data-a="dh_fan|Low">Baixa</div><div class="${fan === "High" ? "on" : ""}" data-a="dh_fan|High">Alta</div></div></div>
      </div>`;
  }

  // Calefacción REHAU (lida da app oficial nun móbil por ADB): temperatura e consigna de cada zona
  _heating() {
    const ok = this._on("binary_sensor.calefaccion_conectada"), out = this._n("sensor.calefaccion_temperatura_exterior");
    const status = !ok ? "Sen conexión co móbil da calefacción" : isNaN(out) ? "Conectada" : `Fóra ${comma(out.toFixed(1))} °C`;
    const tiles = HEAT_ZONES.map(([id, name]) => {
      const t = this._n(`sensor.calefaccion_${id}_temperatura`), c = this._n(`sensor.calefaccion_${id}_consigna`);
      return `<div class="box"><div class="sub">${name}</div>
        <div class="tr small" style="color:${C.amber}">${isNaN(c) ? "" : "Obx. " + comma(c.toFixed(1)) + "°"}</div>
        <div class="big">${isNaN(t) ? "--°" : comma(t.toFixed(1)) + "°"}</div></div>`;
    }).join("");
    return `<div class="card" style="padding:20px">
        <div class="row" style="flex-wrap:nowrap">${ic("radiator", 48, C.amber)}<div style="flex:1;margin-left:8px">
          <div class="title">Calefacción</div><div class="sub">${status}</div></div></div>
        <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(150px,1fr));margin-top:14px">${tiles}</div></div>`;
  }

  // ───────── CÁMARAS ─────────
  _p_cameras() {
    const z = "sensor.camara_movil_zona", t = parseFloat(this._a(z, "temperatura"));
    const pend = (n) => `<div class="card" style="min-height:188px;display:flex;flex-direction:column;justify-content:space-between;align-items:center">
      <div style="align-self:flex-start;font-size:19px;font-weight:600">${n}</div>${ic("video-off-outline", 48, C.text_off)}<div class="sub">Pendente</div></div>`;
    // A imaxe non se repinta coa páxina: mantense a última que chegou (ver _camLoad)
    const img = this._camUrl ? `<img src="${this._camUrl}" style="width:100%;height:100%;object-fit:contain;display:block">` : "";
    return `<div class="head"><div class="title">Cámaras</div></div>
      <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
        <div class="card" style="padding:8px;grid-column:1/-1;max-width:640px"><div class="row" style="padding:2px 6px 8px;flex-wrap:nowrap"><span style="font-size:19px;font-weight:600">Cámara móbil</span>
          <span class="sub" id="camst">${this._camState || "Conectando…"}</span><span style="margin-left:auto">${this._battery()}</span></div>
          <div id="camf" style="aspect-ratio:4/3;background:${C.bg};border-radius:8px;overflow:hidden;display:flex;align-items:center;justify-content:center;color:${C.text_soft};font-size:19px">
            ${img || this._camMsg || "Cargando…"}</div>
          <div class="row" style="padding:8px 4px 2px;flex-wrap:nowrap">
            <div class="row press" style="cursor:pointer;flex:1;flex-wrap:nowrap;gap:4px" data-a="cam_lugar">${ic("map-marker", 20, C.blue)}
              <span style="font-size:19px;font-weight:600">${esc(this._s(z) === "unavailable" ? "--" : this._s(z))}</span></div>
            ${ic("thermometer", 20, C.orange)}<span style="font-size:19px">${isNaN(t) ? "--" : comma(t.toFixed(1)) + " °C"}</span></div>
          <div class="sub" style="padding:2px 4px 4px">${esc(this._a(z, "detalle") || "")}</div></div>
        ${pend("Cámara 1")}${pend("Cámara 2")}</div>`;
  }
  // Batería do móbil da cámara na esquina, coma nun móbil: icona segundo o nivel (co raio se está cargando) e o %
  _battery() {
    const b = this._n("sensor.camara_movil_battery_level");
    if (isNaN(b)) return "";
    const ch = this._on("binary_sensor.camara_movil_cargando"), step = Math.round(b / 10) * 10;
    let icon;
    if (ch) icon = step >= 100 ? "battery-charging-100" : step <= 0 ? "battery-charging-outline" : `battery-charging-${step}`;
    else icon = step >= 100 ? "battery" : step <= 0 ? "battery-outline" : `battery-${step}`;
    const c = ch ? C.green : b <= 15 ? C.red : b <= 30 ? C.amber : C.text;
    return `<span class="row" style="gap:2px;flex-wrap:nowrap">${ic(icon, 22, c)}<span style="font-size:15px;color:${c}">${Math.round(b)} %</span></span>`;
  }
  // Pide unha imaxe dorm só cando chegou a anterior (coma no panel): se se cambia cada 2 s sen esperar,
  // nunha conexión lenta (o móbil fóra da casa) non chega a verse ningunha
  _camLoad() {
    if (this._camBusy && Date.now() - this._camBusy < 15000) return;
    const pic = this._a("camera.camara_movil", "entity_picture");
    if (!pic) return;
    this._camBusy = Date.now();
    const im = new Image(), url = pic + "&t=" + Date.now();
    const done = (ok) => {
      this._camBusy = 0;
      if (ok) { this._camUrl = url; this._camOk = Date.now(); this._camState = "En directo"; this._camMsg = ""; }
      else if (!this._camOk || Date.now() - this._camOk > 10000) {
        this._camState = "Sen conexión";
        if (!this._camOk) this._camMsg = "Non se pode conectar co móbil";
      }
      if (this._page !== "cameras") return;
      const f = this.shadowRoot.querySelector("#camf"), st = this.shadowRoot.querySelector("#camst");
      if (st) st.textContent = this._camState;
      if (!f) return;
      if (ok) {
        let el = f.querySelector("img");
        if (!el) { f.textContent = ""; el = document.createElement("img"); el.style.cssText = "width:100%;height:100%;object-fit:contain;display:block"; f.appendChild(el); }
        el.src = url;
      } else if (!this._camUrl) f.textContent = this._camMsg;
    };
    im.onload = () => done(true);
    im.onerror = () => done(false);
    im.src = url;
  }

  // ───────── MÉTRICAS ─────────
  _p_metrics() {
    const w = "weather.forecast_casa", t = this._a(w, "temperature"), hu = this._a(w, "humidity");
    const kw = this._n("sensor.consumo_casa_potencia"), W = isNaN(kw) ? NaN : kw * 1000;
    const pw = this._pw();
    const c = isNaN(W) ? C.text_off : W >= pw.red ? C.red : W >= pw.amber ? C.amber : C.green;
    const hm = (iso) => (iso ? new Date(iso).toLocaleTimeString("gl-ES", { hour: "2-digit", minute: "2-digit" }) : "--");
    const rise = this._a("sun.sun", "next_rising"), set = this._a("sun.sun", "next_setting");
    const card = (label, icon, color, value, id, extra) => `<div class="card" style="min-height:192px"><div class="sub">${label}</div>
      <div class="tr">${ic(icon, 20, color)}</div><div class="big" style="margin-top:4px">${value}</div>${extra || ""}
      <svg id="${id}" viewBox="0 0 186 60" preserveAspectRatio="none" style="width:100%;height:60px;margin-top:8px"></svg></div>`;
    // Arco de 270° (de 135° a 45°), escala 0 – máximo da casa
    const arc = (frac) => {
      const a0 = 135 * Math.PI / 180, a1 = a0 + 270 * Math.PI / 180 * frac, r = 84, cx = 92, cy = 92;
      const p = (a) => `${cx + r * Math.cos(a)} ${cy + r * Math.sin(a)}`;
      return `M ${p(a0)} A ${r} ${r} 0 ${frac * 270 > 180 ? 1 : 0} 1 ${p(a1)}`;
    };
    const frac = isNaN(W) ? 0 : Math.min(1, Math.max(0.0001, W / pw.max));
    return `<div class="head"><div class="title">Métricas</div><div class="sub">Gráficas: últimas 2 h</div></div>
      <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(200px,1fr))">
        ${card("Exterior", "thermometer", C.orange, t != null ? comma(t.toFixed(1)) + "°" : "--", "sk_t")}
        ${card("Humidade", "water-percent", C.blue, hu != null ? Math.round(hu) + "%" : "--", "sk_h")}
        ${card("Consumo", "lightning-bolt", C.amber, `<span id="pmax" style="font-size:28px;font-weight:700">--</span>`, "sk_p", `<div class="sub">máximo</div>`)}
        <div class="card" style="min-height:192px"><div class="sub">Sol</div>
          <div class="row" style="margin-top:14px">${ic("weather-sunset-up", 28, C.amber)}<span style="font-size:28px;font-weight:700">${hm(rise)}</span></div>
          <div class="row" style="margin-top:18px">${ic("weather-sunset-down", 28, C.orange)}<span style="font-size:28px;font-weight:700">${hm(set)}</span></div></div>
        <div class="card" style="grid-column:span 1;min-height:396px"><div class="sub">Consumo agora</div>
          <div style="position:relative;width:184px;height:184px;margin:12px auto 0">
            <svg viewBox="0 0 184 184" width="184" height="184"><path d="${arc(1)}" stroke="${C.track}" stroke-width="16" fill="none" stroke-linecap="round"/>
            ${isNaN(W) ? "" : `<path d="${arc(frac)}" stroke="${c}" stroke-width="16" fill="none" stroke-linecap="round"/>`}</svg>
            <div style="position:absolute;top:66px;left:0;right:0;text-align:center"><div class="big">${isNaN(W) ? "--" : Math.round(W)}</div><div class="sub">W</div></div>
            <div class="sub" style="position:absolute;left:28px;bottom:-4px;color:${C.text_off}">0</div><div class="sub" style="position:absolute;right:16px;bottom:-4px;color:${C.text_off}">${Math.round(pw.max)} W</div></div>
          <div class="row" style="justify-content:space-between;margin-top:28px"><span class="sub">Tensión</span><span style="font-size:19px">${num(this._n("sensor.consumo_casa_tension"))} V</span></div>
          <div class="row" style="justify-content:space-between;margin-top:20px"><span class="sub">Enerxía total</span><span style="font-size:19px">${num(this._n("sensor.consumo_casa_energia"))} kWh</span></div>
          <div class="sub" style="text-align:center;margin-top:24px">${isNaN(kw) ? "Agardando o medidor" : "Dispoñible " + comma(Math.max(0, 3 - kw).toFixed(1)) + " kW"}</div></div>
      </div>`;
  }
  async _loadSparks() {
    if (this._sparkAt && Date.now() - this._sparkAt < 60000) return this._drawSparks();
    this._sparkAt = Date.now();
    const start = new Date(Date.now() - 2 * 3600 * 1000).toISOString();
    try {
      const [wx, pw] = await Promise.all([
        this._hass.callApi("GET", `history/period/${start}?filter_entity_id=weather.forecast_casa`),
        this._hass.callApi("GET", `history/period/${start}?filter_entity_id=sensor.consumo_casa_potencia&minimal_response&no_attributes`)]);
      const w = wx[0] || [];
      this._spark = { t: w.map((s) => s.attributes && s.attributes.temperature), h: w.map((s) => s.attributes && s.attributes.humidity),
        p: (pw[0] || []).map((s) => parseFloat(s.state) * 1000) };
    } catch (e) { this._spark = {}; }
    this._drawSparks();
  }
  _drawSparks() {
    const draw = (id, vals, color) => {
      const el = this.shadowRoot.querySelector("#" + id);
      vals = (vals || []).filter((v) => v != null && !isNaN(v));
      if (!el || vals.length < 1) return;
      if (vals.length === 1) vals = [vals[0], vals[0]];
      const mn = Math.min(...vals), mx = Math.max(...vals), span = mx - mn || 1;
      const pts = vals.map((v, k) => `${(k * 186 / (vals.length - 1)).toFixed(1)},${(56 - (v - mn) / span * 52).toFixed(1)}`).join(" ");
      el.innerHTML = `<polyline points="${pts}" fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;
    };
    draw("sk_t", this._spark.t, C.orange);
    draw("sk_h", this._spark.h, C.blue);
    draw("sk_p", this._spark.p, C.amber);
    const p = (this._spark.p || []).filter((v) => !isNaN(v)), el = this.shadowRoot.querySelector("#pmax");
    if (el && p.length) el.textContent = Math.round(Math.max(...p)) + " W";
  }

  // ───────── PLANO ─────────
  _p_plan() {
    if (!this._plan) return `<div class="title">Plano</div><div class="sub">Cargando…</div>`;
    const v = this._planView, key = v === 0 ? "p1" : v === 1 ? "p2" : "f" + this._fac;
    const lightOn = LIGHTS.map((l) => this._on(l));
    const lit = new Set(Object.entries(this._plan.lights).filter(([, ls]) => ls.some((i) => lightOn[i])).map(([id]) => id));
    // Persianas: texto do %, cor do botón e da ventá, persiana debuxada da fachada
    const over = {};
    for (const [ci, views] of Object.entries(this._plan.covers)) {
      const i = +ci, p = this._pos(i), off = this._s(COVERS[i][0]) === "unavailable";
      let bar = C.fixture, chip = C.btn;
      if (off) [bar, chip] = [C.red, C.red_chip];
      else if (!isNaN(p) && p >= 99) [bar, chip] = [C.blue, C.blue_chip_open];
      else if (!isNaN(p) && p > 1) [bar, chip] = [C.blue_mid, C.blue_chip];
      const pct = off ? "--" : isNaN(p) ? "…" : `${p.toFixed(0)}%`;
      for (const cv of views) {
        over[cv.chip] = { bg: chip };
        over[cv.label] = { text: cv.prefix + pct };
        if (cv.bar) over[cv.bar] = { bg: bar };
        if (cv.blind && !isNaN(p)) over[cv.blind] = { h: Math.round(cv.bh * (100 - Math.min(100, Math.max(0, p))) / 100) };
      }
    }
    const html = this._plan.views[key].map((n) => this._node(n, lit, over)).join("");
    // Resumo: luces acesas (piso 1) ou lado da fachada, e persianas abertas
    const vc = VIEW_COVERS[v < 2 ? v : 2 + this._fac];
    const open = vc.filter((i) => this._pos(i) > 1).length;
    const sum = (icon, color, a, b) => `<div style="text-align:center">${ic(icon, 20, color)}<div style="font-size:19px;font-weight:600;color:#fff">${a}</div><div class="sub">${b}</div></div>`;
    let top = "";
    const interior = LIGHTS.map((_, i) => i).filter((i) => LIGHT_INTERIOR[i]);
    if (v === 0) top = sum("ceiling-light", C.amber, `${interior.filter((i) => lightOn[i]).length}/${interior.length}`, "acesas");
    if (v === 2) top = sum("compass-outline", C.blue, FAC_NAME[this._fac], FAC_DIR[this._fac]);
    const ext = lightOn[L.exterior];
    return `<div class="head"><div class="title">Plano</div><div class="sp"></div>
        <div class="tabs">${["Piso 1", "Piso 2", "Fachada"].map((t, k) => `<div class="${k === v ? "on" : ""}" data-a="planview|${k}">${t}</div>`).join("")}</div></div>
      <div class="planrow">
        <div class="plancol">
          <div class="card sumcard">${top}${sum("window-shutter", C.blue, `${open}/${vc.length}`, "abertas")}</div>
          <div class="act ${ext ? "lit" : ""}" style="height:80px;align-items:center;padding:6px" data-a="toggle|${LIGHTS[L.exterior]}">${ic("outdoor-lamp", 28)}<div class="small">Exterior</div></div>
        </div>
        <div style="flex:1;min-width:0">
          ${v === 2 ? `<div class="fac"><div data-a="fac|-1">${ic("chevron-left", 20, C.text_sec)}${FAC_SHORT[(this._fac + 3) % 4]}</div>
            <div data-a="fac|1">${FAC_SHORT[(this._fac + 1) % 4]}${ic("chevron-right", 20, C.text_sec)}</div></div>` : ""}
          <div class="planwrap" id="pw"><div class="plan" id="plan">${html}</div></div></div></div>`;
  }
  _fitPlan() {
    const wrap = this.shadowRoot && this.shadowRoot.querySelector("#pw");
    if (!wrap) return;
    this._ro.disconnect();
    this._ro.observe(wrap);
    const s = Math.min(wrap.clientWidth / 606, 1.6);
    wrap.style.height = Math.round(468 * s) + "px";
    this.shadowRoot.querySelector("#plan").style.transform = `scale(${s})`;
  }
  // Un elemento do plano (as mesmas coordenadas ca LVGL); "lit" marca o estado CHECKED
  _node(n, lit, over) {
    const on = n.id && lit.has(n.id), st = Object.assign({}, n, on ? n.chk : null, over[n.id] || {});
    if (n.t === "line") {
      const pts = n.pts.map((p) => p.join(",")).join(" ");
      return `<svg class="pn" style="left:0;top:0;overflow:visible" width="1" height="1"><polyline points="${pts}" fill="none" stroke="${st.lc}" stroke-width="${n.lw}" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    }
    const css = [];
    const al = n.align || "TOP_LEFT", x = n.x || 0, y = n.y || 0;
    const tx = /MID|CENTER/.test(al) && !/LEFT_MID|RIGHT_MID/.test(al) ? "-50%" : "0", ty = /LEFT_MID|RIGHT_MID|^CENTER$/.test(al) ? "-50%" : "0";
    css.push(/RIGHT/.test(al) ? `right:${-x}px` : tx === "-50%" ? `left:calc(50% + ${x}px)` : `left:${x}px`);
    css.push(/BOTTOM/.test(al) ? `bottom:${-y}px` : ty === "-50%" ? `top:calc(50% + ${y}px)` : `top:${y}px`);
    if (tx !== "0" || ty !== "0") css.push(`transform:translate(${tx},${ty})`);
    const dim = (v) => (typeof v === "string" ? v : v + "px");
    if (n.t === "label") {
      css.push(`color:${st.tc || C.text};font-size:${n.fs}px`, n.fs >= 19 ? "font-weight:600" : "");
      const body = n.icon ? ic(n.icon, n.fs) : esc(st.text);
      return `<div class="pl" style="${css.join(";")}">${body}</div>`;
    }
    if (n.t === "image") {
      css.push(`opacity:${st.o ?? 1}`, "pointer-events:none");
      return `<img class="pn" src="${BASE}plano/${n.src}" style="${css.join(";")}">`;
    }
    if (n.w != null) css.push(`width:${dim(n.w)}`);
    if (st.h != null || n.h != null) css.push(`height:${dim(st.h ?? n.h)}`);
    if (st.bg && (st.bo ?? 1) > 0) css.push(`background:${st.bg}`, st.bo != null && st.bo < 1 ? `background:${st.bg}${Math.round(st.bo * 255).toString(16).padStart(2, "0")}` : "");
    if (st.r) css.push(`border-radius:${st.r}px`);
    if (st.bw) css.push(n.bs ? `border-${n.bs.toLowerCase()}:${st.bw}px solid ${st.bc || "#000"}` : `border:${st.bw}px solid ${st.bc || "#000"}`);
    if (n.hidden) css.push("display:none");
    let act = "";
    if (n.light) act = `data-a="toggle|${n.light}"`;
    else if (n.cover != null) act = `data-a="detail|${n.cover}"`;
    const kids = (n.kids || []).map((k) => this._node(k, lit, over)).join("");
    return `<div class="pn ${act ? "click" : ""}" ${act} style="${css.join(";")}">${kids}</div>`;
  }

  // ───────── AUTOMATIZACIÓNS ─────────
  _p_auto() {
    const away = this._on("input_boolean.fora_da_casa");
    const s = sunAt(Date.now() / 1000, this._hass.config.latitude, this._hass.config.longitude);
    const phase = s.el > -1 ? 0 : new Date().getHours() >= 12 ? 1 : 2;
    const ph = (k, icon, color, name, txt) => `<div class="phase ${k === phase ? "on" : ""}"><div class="row">${ic(icon, 28, color)}
      <span style="font-size:19px;font-weight:600">${name}</span>${k === phase ? `<span class="small" style="margin-left:auto;color:${C.amber}">AGORA</span>` : ""}</div>
      <div class="sub" style="margin-top:10px">${txt}</div></div>`;
    return `<div class="head"><div><div class="title">Automatizacións</div>
      <div class="sub" style="margin-top:6px">Funcionan en Home Assistant aínda que o panel estea apagado</div></div></div>
      <div class="card" style="padding:20px;border:2px solid ${away ? C.amber : C.card};background:${away ? C.amber_bg_dim : C.card}">
        <div class="row" style="flex-wrap:nowrap"><div style="width:72px;height:72px;border-radius:36px;background:${C.btn};display:flex;align-items:center;justify-content:center;flex:none">
          ${ic("home-export-outline", 48, away ? C.amber : C.text_sec)}</div>
          <div style="flex:1;margin-left:12px"><div class="title">Fora da casa</div><div style="font-size:19px;color:${away ? C.amber : C.text_sec}">${away ? "Activada" : "Desactivada"}</div></div>
          <div class="sw ${away ? "on" : ""}" data-a="away"></div></div>
        <div class="sub" style="margin-top:16px;color:${C.text_soft}">Simula que hai xente na casa: as luces acéndense e apáganse ao chou ao serán e as persianas móvense ao longo do día segundo lles dea o sol.</div></div>
      <div class="grid g3" style="margin-top:14px">
        ${ph(0, "weather-sunny", C.amber, "Día", "Persianas ao chou: pouco abertas (5–20 %) onde dá o sol e máis (50–90 %) onde non. Cambian ao longo do día.")}
        ${ph(1, "weather-sunset", C.orange, "Serán", "Desde que escurece ata as 00:00, as luces acéndense e apáganse ao chou e as persianas quedan ao 40–60 % para que se vexan.")}
        ${ph(2, "weather-night", C.blue, "Madrugada", "Persianas case pechadas (20–40 %). Unha vez por hora acéndese unha luz ao chou durante uns segundos.")}</div>`;
  }

  // ───────── DEPÓSITO ─────────
  _p_fuel() {
    const lv = this._n("sensor.gasoil_nivel"), l = this._n("sensor.gasoil_litros"), cap = this._n("input_number.gasoil_capacidade");
    const p = isNaN(lv) ? NaN : Math.min(100, Math.max(0, lv)), fc = p < 10 ? C.red : p < 25 ? C.amber : C.fuel;
    const st = this._s("sensor.tanque_gasoil_estado"), d = this._n("sensor.gasoil_altura");
    let status = "Medidor: " + ({ normal: "normal", high: "nivel alto", low: "nivel baixo" }[st] || (["unavailable", "unknown"].includes(st) ? "sen conexión" : st));
    if (!isNaN(d)) status += ` · altura ${comma(d.toFixed(2))} m`;
    const week = this._n("sensor.gasoil_consumo_da_semana"), avg = this._n("sensor.gasoil_media_semanal"), days = this._n("sensor.gasoil_dias_restantes");
    const lit = (v) => (isNaN(v) ? "--" : num(v) + " L");
    // Último recheo: data e "845 L · hai N días"
    const last = this._a("sensor.gasoil_consumido", "ultimo_recheo"), lr = this._a("sensor.gasoil_consumido", "litros_recheo");
    let refill = "--", refillSub = lr != null ? `${Math.round(lr)} L` : "";
    if (last) {
      const dt = new Date(last), n = Math.max(0, Math.round((Date.now() - new Date(dt.getFullYear(), dt.getMonth(), dt.getDate(), 12)) / 86400000));
      refill = `${String(dt.getDate()).padStart(2, "0")}/${String(dt.getMonth() + 1).padStart(2, "0")}`;
      refillSub += (refillSub ? " · " : "") + (n === 0 ? "hoxe" : n === 1 ? "onte" : `hai ${n} días`);
    }
    const card = (t, icon, color, v, sub) => `<div class="card" style="min-height:112px;padding:14px"><div class="sub">${t}</div><div class="tr">${ic(icon, 20, color)}</div>
      <div style="font-size:28px;font-weight:700;margin-top:8px">${v}</div><div class="sub" style="margin-top:4px">${sub}</div></div>`;
    return `<div class="head"><div><div class="title">Depósito de gasoil</div><div class="sub" style="margin-top:6px">${status}</div></div></div>
      <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(236px,1fr));align-items:start">
        <div class="card" style="text-align:center"><div class="tank"><div class="fill" style="height:${isNaN(p) ? 0 : p}%;background:${fc}"></div>
          ${[68, 135, 202].map((b) => `<div style="position:absolute;right:6px;bottom:${b}px;width:18px;height:2px;background:${C.text_dim}cc"></div>`).join("")}
          <div class="big" style="position:absolute;top:50%;left:0;right:0;transform:translateY(-50%)">${isNaN(p) ? "--" : p.toFixed(0) + "%"}</div></div>
          <div style="font-size:28px;font-weight:700;margin-top:10px">${isNaN(l) ? "-- L" : l.toFixed(0) + " L"}</div><div class="sub">${isNaN(cap) ? "" : `de ${cap.toFixed(0)} L`}</div></div>
        <div><div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(160px,1fr))">
          ${card("Consumo desta semana", "fire", C.orange, lit(week), "desde o luns")}
          ${card("Media semanal", "chart-bar", C.blue, isNaN(avg) ? "--" : lit(avg) + "/sem", isNaN(avg) ? "aínda sen datos" : "litros por semana")}
          ${card("Chega para", "calendar-clock", C.green, isNaN(days) ? "--" : days.toFixed(0) + " días", isNaN(days) ? "aínda sen datos" : "ao ritmo medio")}
          ${card("Último recheo", "gas-station", C.amber, refill, refillSub)}</div>
          <div class="card" style="margin-top:12px"><div class="sub">Consumo por semanas (litros)</div>${this._weekBars(week)}</div></div></div>`;
  }
  _weekBars(week) {
    let s = String(this._a("sensor.gasoil_historial_semanal", "semanas") || "");
    const h = s.startsWith("s:") && s.length > 2 ? s.slice(2).split(",").map(parseFloat) : [];
    const v = [], has = [];
    for (let j = 0; j < 6; j++) { const k = h.length - 6 + j; has.push(k >= 0); v.push(k >= 0 ? h[k] : 0); }
    has.push(!isNaN(week)); v.push(isNaN(week) ? 0 : week);
    const mx = Math.max(1, ...v), now = new Date(), dow = (now.getDay() + 6) % 7;
    return `<div class="bars">${v.map((x, j) => {
      const mon = new Date(now.getFullYear(), now.getMonth(), now.getDate() - dow - 7 * (6 - j), 12), sun = new Date(mon.getTime() + 6 * 86400000);
      const lbl = mon.getMonth() === sun.getMonth() ? `${mon.getDate()}–${sun.getDate()}<br>${MES[mon.getMonth()]}`
        : `${mon.getDate()}–${sun.getDate()}<br>${MES[mon.getMonth()]}-${MES[sun.getMonth()]}`;
      const hb = has[j] ? Math.max(2, Math.round(32 * x / mx)) : 2;
      return `<div><div style="color:${C.text_soft};height:18px">${has[j] ? x.toFixed(0) : ""}</div><div class="bar" style="height:${hb}px;opacity:${has[j] ? 1 : 0.3};margin-top:${34 - hb}px"></div>
        <div style="color:${j === 6 ? C.text : C.text_sec};line-height:1.2">${lbl}</div></div>`;
    }).join("")}</div>`;
  }

  // ───────── FOTOS ─────────
  _p_photos() {
    const split = (a, p) => { const s = String(this._a("sensor.fotos_panel", a) || ""); return s.startsWith(p) && s.length > p.length ? s.slice(p.length).split("|") : []; };
    const files = split("fotos_web", "w:"), titles = split("titulos", "t:"), n = files.length;
    if (!n) return `<div class="photo"><div style="font-size:19px;color:${C.text_soft};text-align:center;padding:16px">Aínda non hai fotos.<br>Súbeas en Home Assistant: Multimedia → Fotos panel</div></div>`;
    const i = ((this._photo % n) + n) % n;
    let t = titles[i] || "";
    if (/^(IMG|DSC|PXL)/.test(t)) t = "";
    // a seguinte xa se pide ao navegador para que o cambio sexa inmediato
    const next = files[(i + 1) % n];
    return `<div class="photo"><img src="/local/fotos_panel/${files[i]}"></div><link rel="prefetch" href="/local/fotos_panel/${next}">
      <div class="row" style="margin-top:8px;flex-wrap:nowrap"><button class="btn" style="width:84px" data-a="photo|-1">${ic("chevron-left", 28)}</button>
      <div style="flex:1;font-size:19px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding:0 8px">${esc(t)}</div>
      <span class="sub">${i + 1} / ${n}</span><button class="btn" style="width:84px" data-a="photo|1">${ic("chevron-right", 28)}</button></div>`;
  }
}

customElements.define("casa-panel-card", CasaPanelCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "casa-panel-card", name: "Panel da casa", description: "A pantalla do panel ESP32 en Home Assistant" });
