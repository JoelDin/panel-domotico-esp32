// Utilidades del panel: historial para mini-gráficas y navegación entre páginas
#pragma once
#include "esphome/components/lvgl/lvgl_esphome.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/text_sensor/text_sensor.h"
#include "esphome/core/time.h"
#include <string>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <vector>
#include "esp_memory_utils.h"

namespace panel {

// Historial circular de una magnitud (60 muestras = 2 h con muestreo cada 2 min)
struct Spark {
  static constexpr int N = 60;
  float v[N];
  int count = 0;

  void add(float x) {
    if (std::isnan(x))
      return;
    if (count < N) {
      v[count++] = x;
      return;
    }
    memmove(v, v + 1, (N - 1) * sizeof(float));
    v[N - 1] = x;
  }

  float max_value() const {
    float m = v[0];
    for (int i = 1; i < count; i++)
      m = std::max(m, v[i]);
    return m;
  }
};

// Redibuja una línea LVGL con el historial escalado a w x h píxeles
inline void draw(esphome::lvgl::LvLineType *line, const Spark &s, int w, int h) {
  if (s.count == 0)
    return;
  float mn = s.v[0], mx = s.v[0];
  for (int i = 1; i < s.count; i++) {
    mn = std::min(mn, s.v[i]);
    mx = std::max(mx, s.v[i]);
  }
  float span = mx - mn;
  if (span < 1e-3f) {
    mn -= 0.5f;
    span = 1.0f;
  }
  const int n = s.count < 2 ? 2 : s.count;
  esphome::FixedVector<lv_point_precise_t> pts;
  pts.init(n);
  for (int i = 0; i < n; i++) {
    const float val = s.v[s.count < 2 ? 0 : i];
    const float x = (float) i * w / (n - 1);
    const float y = 3 + (h - 6) * (1.0f - (val - mn) / span);
    pts.push_back({(lv_value_precise_t) x, (lv_value_precise_t) y});
  }
  line->set_points(std::move(pts));
}

// Páginas (mismo orden que en lvgl-ui.yaml). Las NAV_PAGES primeras tienen botón en la barra lateral.
enum Page : uint8_t {
  P_HOME, P_LIGHTS, P_COVERS, P_CLIMATE, P_CAMERAS, P_METRICS, P_PLAN, P_AUTOMATIONS, P_COVER_DETAIL, P_SLEEP
};
constexpr size_t NAV_PAGES = 8;

// Muestra la página idx y, si está en la barra lateral, marca su botón
inline void go(esphome::lvgl::LvglComponent *lv, lv_obj_t *nav, size_t idx) {
  lv->show_page(idx, LV_SCR_LOAD_ANIM_NONE, 0);
  if (idx < NAV_PAGES)
    lv_buttonmatrix_set_button_ctrl(nav, idx, LV_BUTTONMATRIX_CTRL_CHECKED);
}

// ── Persianas: tabla común para la página de detalle ──
// CONFIGURACIÓN DE LA CASA: una fila por persiana (entidad de Home Assistant, nombre en pantalla y piso).
// El índice de cada fila es el «idx» que se usa en panel-8048s070.yaml, lvgl-ui.yaml y tools/gen_plano.py.
struct CoverInfo {
  const char *entity;
  const char *name;
  const char *floor;
};
inline const CoverInfo COVERS[] = {
    {"cover.persiana_sala", "Salón", "PISO 1"},
    {"cover.estor_ventanal", "Ventanal", "PISO 1 · SALÓN"},
    {"cover.persiana_cocina", "Cociña", "PISO 1"},
    {"cover.persiana_despacho", "Estudo", "PISO 1"},
    {"cover.persiana_dormitorio", "Dormitorio", "PISO 1"},
    {"cover.persiana_pasillo", "Pasillo", "PISO 1"},
    {"cover.persiana_bano_blanco", "Baño", "PISO 1"},
    {"cover.persiana_habitacion_principal", "Hab. principal", "PISO 2"},
    {"cover.persiana_habitacion_1", "Hab. 1", "PISO 2"},
    {"cover.persiana_habitacion_2", "Hab. 2", "PISO 2"},
    {"cover.persiana_bano_arriba", "Baño arriba", "PISO 2"},
};
constexpr int N_COVERS = sizeof(COVERS) / sizeof(COVERS[0]);

// Sensores de cada persiana (se registran al arrancar, ver on_boot)
inline esphome::sensor::Sensor *cover_pos[N_COVERS]{};
inline esphome::text_sensor::TextSensor *cover_state[N_COVERS]{};

inline float pos_of(int i) {
  auto *s = (i >= 0 && i < N_COVERS) ? cover_pos[i] : nullptr;
  return (s != nullptr && s->has_state()) ? s->state : NAN;
}
inline bool unavailable(int i) {
  auto *t = (i >= 0 && i < N_COVERS) ? cover_state[i] : nullptr;
  return t != nullptr && t->has_state() && t->state == "unavailable";
}

// Estado legible ("Pechada", "Abriendo"…). Las persianas sin sensor de fin de carrera dan "unknown":
// se deduce de la posición.
inline std::string state_text(int i) {
  auto *t = (i >= 0 && i < N_COVERS) ? cover_state[i] : nullptr;
  const std::string st = (t != nullptr && t->has_state()) ? t->state : "";
  if (st == "unavailable")
    return "Sen conexión";
  if (st == "opening")
    return "Subindo";
  if (st == "closing")
    return "Baixando";
  const float p = pos_of(i);
  if (std::isnan(p))
    return st == "closed" ? "Pechada" : (st == "open" ? "Aberta" : "Descoñecido");
  if (p <= 1)
    return "Pechada";
  if (p >= 99)
    return "Aberta";
  char buf[24];
  snprintf(buf, sizeof(buf), "Aberta ao %.0f %%", p);
  return buf;
}
inline std::string pct_text(int i) {
  if (unavailable(i))
    return "Sen conexión";
  const float p = pos_of(i);
  if (std::isnan(p))
    return "--";
  char buf[8];
  snprintf(buf, sizeof(buf), "%.0f%%", p);
  return buf;
}

// Objeto LVGL de un id de ESPHome: los widgets simples ya son lv_obj_t*; líneas, botoneras… lo envuelven
inline lv_obj_t *obj_of(lv_obj_t *o) { return o; }
template<typename T> inline lv_obj_t *obj_of(T *w) { return w->obj; }

// ── Plano: elementos que muestran luces y persianas (los enlaza el script plan_register, generado) ──
// Luces: 0 salón·cociña, 1 pasillo, 2 mesa do estudo, 3 exteriores
constexpr int N_LIGHTS = 4;
inline std::vector<lv_obj_t *> light_objs[N_LIGHTS];
inline bool light_on[N_LIGHTS]{};

// Una persiana en una vista: botón con el %, su texto, la ventana sobre la pared (plantas)
// o la persiana dibujada que baja (fachada, alto = blind_h al estar pechada)
struct CoverView {
  lv_obj_t *chip;
  lv_obj_t *label;
  lv_obj_t *bar;
  lv_obj_t *blind;
  int16_t blind_h;
  const char *prefix;
};
inline std::vector<CoverView> cover_views[N_COVERS];

// Vista del plano (0 piso 1, 1 piso 2, 2 fachada), lado de la fachada que se ve y resumen en la columna
inline int plan_view = 0;
inline int fac_side = 0;
// Fachadas, en el orden en que gira ▶ (el mismo que FACADES en tools/gen_plano.py).
// CASA DE EJEMPLO: principal al sur, lateral este, trasera al norte y lateral oeste. Cámbialo para tu casa.
inline const char *const FAC_NAME[4] = {"Principal", "Lateral", "Traseira", "Lateral"};
inline const char *const FAC_DIR[4] = {"sur", "leste", "norte", "oeste"};
inline const char *const FAC_SHORT[4] = {"Sur", "Leste", "Norte", "Oeste"};
inline lv_obj_t *fac_views[4]{};
inline lv_obj_t *fac_prev_lbl = nullptr, *fac_next_lbl = nullptr;
// Resumen: grupos de la columna (luces, lado de la fachada, persianas) y sus textos
inline lv_obj_t *sum_light_box = nullptr, *sum_light_val = nullptr, *sum_cover_box = nullptr, *sum_cover_val = nullptr;
inline lv_obj_t *sum_side_box = nullptr, *sum_side_name = nullptr, *sum_side_dir = nullptr;
// Persianas de cada vista: piso 1, piso 2 y las cuatro fachadas
inline const int8_t VIEW_COVERS[6][8] = {{0, 1, 2, 3, 4, 5, 6, -1}, {7, 8, 9, 10, -1}, {1, 8, 9, -1},
                                         {3, 4, -1},                {10, 7, 5, -1},   {6, 2, 0, -1}};

inline void plan_summary() {
  if (sum_cover_val == nullptr)
    return;
  const int v = plan_view < 2 ? plan_view : 2 + fac_side;
  int open = 0, total = 0;
  for (int k = 0; k < 8 && VIEW_COVERS[v][k] >= 0; k++) {
    total++;
    const float p = pos_of(VIEW_COVERS[v][k]);
    if (!std::isnan(p) && p > 1)
      open++;
  }
  char b[12];
  snprintf(b, sizeof(b), "%d/%d", open, total);
  lv_label_set_text(sum_cover_val, b);
  // Arriba: luces acesas (piso 1, sin contar las exteriores, que tienen su botón) o el lado de la fachada;
  // en el piso 2 solo hay persianas y su grupo queda centrado en la tarjeta
  lv_obj_t *top = nullptr;
  if (plan_view == 0) {
    int on = 0;
    for (int i = 0; i < 3; i++)
      on += light_on[i] ? 1 : 0;
    snprintf(b, sizeof(b), "%d/3", on);
    lv_label_set_text(sum_light_val, b);
    top = sum_light_box;
  } else if (plan_view == 2) {
    lv_label_set_text(sum_side_name, FAC_NAME[fac_side]);
    lv_label_set_text(sum_side_dir, FAC_DIR[fac_side]);
    top = sum_side_box;
  }
  for (lv_obj_t *o : {sum_light_box, sum_side_box}) {
    if (o == top)
      lv_obj_remove_flag(o, LV_OBJ_FLAG_HIDDEN);
    else
      lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);
  }
  if (top != nullptr)
    lv_obj_set_y(top, 10);
  lv_obj_set_y(sum_cover_box, top != nullptr ? 90 : 50);
}

// Muestra un lado de la fachada (0–3) y pone en los botones ◀ ▶ el nombre de los lados vecinos
inline void fac_show(int side) {
  fac_side = (side % 4 + 4) % 4;
  for (int k = 0; k < 4; k++) {
    if (fac_views[k] == nullptr)
      continue;
    if (k == fac_side)
      lv_obj_remove_flag(fac_views[k], LV_OBJ_FLAG_HIDDEN);
    else
      lv_obj_add_flag(fac_views[k], LV_OBJ_FLAG_HIDDEN);
  }
  if (fac_prev_lbl != nullptr) {
    lv_label_set_text(fac_prev_lbl, FAC_SHORT[(fac_side + 3) % 4]);
    lv_label_set_text(fac_next_lbl, FAC_SHORT[(fac_side + 1) % 4]);
  }
  plan_summary();
}

// Deslizar el dedo sobre la fachada: hacia la izquierda gira al lado siguiente, hacia la derecha al anterior
inline void fac_gesture_cb(lv_event_t *e) {
  const lv_dir_t dir = lv_indev_get_gesture_dir(lv_indev_active());
  if (dir == LV_DIR_LEFT)
    fac_show(fac_side + 1);
  else if (dir == LV_DIR_RIGHT)
    fac_show(fac_side - 1);
}

// ── Detalle de persiana: ventana dibujada (cristal + persiana que baja) y tarjeta del sol ──
// Hacia dónde mira la ventana de cada persiana (grados: 0 norte, 90 este, 180 sur, 270 oeste), en el orden de COVERS,
// y luz de la sala de cada ventana (-1 = sin luz). Valores de la casa de ejemplo: cámbialos para tu casa.
inline const int16_t COVER_FACING[N_COVERS] = {90, 180, 90, 270, 270, 0, 270, 0, 180, 180, 90};
inline const int8_t COVER_LIGHT[N_COVERS] = {0, 0, 0, 2, -1, 1, -1, -1, -1, -1, -1};
inline int detail = -1;
inline lv_obj_t *cd_glass = nullptr, *cd_blind = nullptr;
inline int16_t cd_blind_max = 360;   // alto de la persiana pechada (interior de la ventana)
constexpr int16_t CD_BLIND_MIN = 10; // aberta del todo: queda a la vista el cajón con el riel

// Persiana del detalle según la posición p (0 = pechada): baja desde arriba
inline void detail_blind(float p) {
  if (cd_blind == nullptr || std::isnan(p))
    return;
  const float closed = (100.0f - std::clamp(p, 0.0f, 100.0f)) / 100.0f;
  lv_obj_set_height(cd_blind, CD_BLIND_MIN + (int32_t) lroundf((cd_blind_max - CD_BLIND_MIN) * closed));
}
// Cristal amarelado si la luz de esa sala está encendida
inline void detail_glass() {
  if (cd_glass == nullptr)
    return;
  const int l = (detail >= 0 && detail < N_COVERS) ? COVER_LIGHT[detail] : -1;
  if (l >= 0 && light_on[l])
    lv_obj_add_state(cd_glass, LV_STATE_CHECKED);
  else
    lv_obj_remove_state(cd_glass, LV_STATE_CHECKED);
}

// Luz encendida/apagada: marca (estado CHECKED) sus salas, lámparas y botones del plano
inline void set_light(int i, bool on) {
  if (i < 0 || i >= N_LIGHTS)
    return;
  light_on[i] = on;
  for (auto *o : light_objs[i]) {
    if (on)
      lv_obj_add_state(o, LV_STATE_CHECKED);
    else
      lv_obj_remove_state(o, LV_STATE_CHECKED);
  }
  detail_glass();
  plan_summary();
}

// Persiana: % en sus botones, color de la ventana y persiana dibujada en la fachada
inline void cover_refresh(int i) {
  if (i < 0 || i >= N_COVERS)
    return;
  const float p = pos_of(i);
  const bool off = unavailable(i);
  uint32_t bar = 0x4A5260, chip = 0x262E3A;
  if (off) {
    bar = 0xFF6B6B;
    chip = 0x4A2328;
  } else if (!std::isnan(p) && p >= 99) {
    bar = 0x7CC8FF;
    chip = 0x1F4E6E;
  } else if (!std::isnan(p) && p > 1) {
    bar = 0x4C9AD0;
    chip = 0x23405A;
  }
  char pct[8];
  if (off)
    snprintf(pct, sizeof(pct), "--");
  else if (std::isnan(p))
    snprintf(pct, sizeof(pct), "…");
  else
    snprintf(pct, sizeof(pct), "%.0f%%", p);
  for (auto &v : cover_views[i]) {
    std::string t = std::string(v.prefix) + pct;
    lv_label_set_text(v.label, t.c_str());
    lv_obj_set_style_bg_color(v.chip, lv_color_hex(chip), LV_PART_MAIN);
    if (v.bar != nullptr)
      lv_obj_set_style_bg_color(v.bar, lv_color_hex(bar), LV_PART_MAIN);
    if (v.blind != nullptr && !std::isnan(p))
      lv_obj_set_height(v.blind, (int32_t) lroundf(v.blind_h * (100.0f - std::clamp(p, 0.0f, 100.0f)) / 100.0f));
  }
  plan_summary();
}

// Cambia la vista del plano: muestra su contenedor y actualiza el resumen
inline void plan_show(int view, lv_obj_t *const views[3]) {
  plan_view = view;
  for (int k = 0; k < 3; k++) {
    if (k == view)
      lv_obj_remove_flag(views[k], LV_OBJ_FLAG_HIDDEN);
    else
      lv_obj_add_flag(views[k], LV_OBJ_FLAG_HIDDEN);
  }
  plan_summary();
}

// ── Sol: posición calculada en el panel (fórmulas de la NOAA, error < 0,5°) ──
inline double home_lat = NAN, home_lon = NAN;

// Azimut (0 = norte, 90 = leste) y altura del sol en grados para el instante t (UTC)
inline void sun_at(time_t t, float &az, float &el) {
  constexpr double R = M_PI / 180.0;
  const double n = t / 86400.0 + 2440587.5 - 2451545.0;   // días desde J2000
  const double L = fmod(280.460 + 0.9856474 * n, 360.0);
  const double g = fmod(357.528 + 0.9856003 * n, 360.0) * R;
  const double lam = (L + 1.915 * sin(g) + 0.020 * sin(2 * g)) * R;
  const double eps = (23.439 - 0.0000004 * n) * R;
  const double ra = atan2(cos(eps) * sin(lam), cos(lam));
  const double dec = asin(sin(eps) * sin(lam));
  const double gmst = fmod(18.697374558 + 24.06570982441908 * n, 24.0);
  const double h = (gmst * 15.0 + home_lon) * R - ra;
  const double lat = home_lat * R;
  el = (float) (asin(sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(h)) / R);
  double a = atan2(-sin(h), tan(dec) * cos(lat) - sin(lat) * cos(h)) / R;
  az = (float) fmod(a + 360.0, 360.0);
}

// ¿Le da el sol a una fachada orientada a `facing` grados? (sol por encima de 2° y por delante de la pared)
inline float angle_diff(float a, float b) { return fabsf(fmodf(a - b + 540.0f, 360.0f) - 180.0f); }
inline bool sun_on_face(time_t t, int facing) {
  float az, el;
  sun_at(t, az, el);
  return el > 2.0f && angle_diff(az, (float) facing) < 85.0f;
}

inline const char *dir_name(int facing) {
  static const char *const N[4] = {"norte", "leste", "sur", "oeste"};
  return N[((facing + 45) % 360) / 90];
}

// Tarjeta del sol del detalle: icono, frase, fachada, posición del sol, nubes y próxima hora de cambio
inline lv_obj_t *sun_icon = nullptr, *sun_title = nullptr, *sun_face = nullptr, *sun_pos = nullptr,
                *sun_cloud = nullptr, *sun_next = nullptr;
inline void sun_card(time_t now, float clouds) {
  if (sun_title == nullptr || detail < 0 || detail >= N_COVERS)
    return;
  const int facing = COVER_FACING[detail];
  char b[64];
  snprintf(b, sizeof(b), "Fachada %s (%d°)", dir_name(facing), facing);
  lv_label_set_text(sun_face, b);
  if (std::isnan(home_lat) || now < 1600000000) {
    lv_label_set_text(sun_icon, "\U000F05A8");
    lv_label_set_text(sun_title, "Sen hora aínda");
    lv_label_set_text(sun_pos, "");
    lv_label_set_text(sun_cloud, "");
    lv_label_set_text(sun_next, "");
    return;
  }
  float az, el;
  sun_at(now, az, el);
  const bool on = sun_on_face(now, facing);
  const char *icon, *title;
  uint32_t color;
  if (el < -0.83f) {
    icon = "\U000F0594", title = "É de noite", color = 0x8A93A0;
  } else if (!on) {
    icon = "\U000F05A8", title = "Non lle dá o sol agora", color = 0xB8BEC7;
  } else if (!std::isnan(clouds) && clouds >= 80) {
    icon = "\U000F0590", title = "Sol tapado polas nubes", color = 0xC9CED6;
  } else if (!std::isnan(clouds) && clouds >= 50) {
    icon = "\U000F0595", title = "Dálle o sol a ratos", color = 0xE8C060;
  } else {
    icon = "\U000F0599", title = "Dálle o sol agora", color = 0xF5B841;
  }
  lv_label_set_text(sun_icon, icon);
  lv_obj_set_style_text_color(sun_icon, lv_color_hex(color), LV_PART_MAIN);
  lv_label_set_text(sun_title, title);
  if (el < -0.83f)
    snprintf(b, sizeof(b), "Sol baixo o horizonte");
  else
    snprintf(b, sizeof(b), "Sol ao %s (%.0f°), altura %.0f°", dir_name((int) lroundf(az)), az, el);
  lv_label_set_text(sun_pos, b);
  if (std::isnan(clouds))
    snprintf(b, sizeof(b), "Nubes: --");
  else
    snprintf(b, sizeof(b), "Nubes: %.0f %%", clouds);
  lv_label_set_text(sun_cloud, b);
  // Próximo cambio (en pasos de 10 min, hasta 24 h): cuándo deja de darle o cuándo empieza
  const auto today = esphome::ESPTime::from_epoch_local(now);
  for (time_t t = now + 600; t <= now + 86400; t += 600) {
    if (sun_on_face(t, facing) == on)
      continue;
    const auto at = esphome::ESPTime::from_epoch_local(t);
    if (on)
      snprintf(b, sizeof(b), "Dálle ata as %02d:%02d, máis ou menos", at.hour, at.minute);
    else if (at.day_of_year == today.day_of_year)
      snprintf(b, sizeof(b), "Daralle a partir das %02d:%02d", at.hour, at.minute);
    else
      snprintf(b, sizeof(b), "Hoxe xa non. Mañá desde as %02d:%02d", at.hour, at.minute);
    lv_label_set_text(sun_next, b);
    return;
  }
  lv_label_set_text(sun_next, on ? "" : "Nesta época non lle dá o sol");
}

// ── Consumo (medidor Tuya, en kW) ──
// Cuando la WiFi de la Pi o el medidor se reconectan, HA deja la potencia en "unknown" unos minutos
// hasta que el medidor vuelve a enviarla: se mantiene el último valor en gris en vez de mostrar "nan".
inline float power_last = NAN;
inline void power_show(float kw, lv_obj_t *home_lbl, lv_obj_t *big_lbl, lv_obj_t *arc, lv_obj_t *free_lbl) {
  const bool fresh = !std::isnan(kw);
  if (fresh)
    power_last = kw;
  const float v = power_last;
  char b[40];
  if (std::isnan(v)) {
    lv_label_set_text(home_lbl, "-- W");
    lv_label_set_text(big_lbl, "--");
    lv_arc_set_value(arc, 0);
    lv_label_set_text(free_lbl, "Agardando o medidor");
    return;
  }
  const float w = v * 1000.0f;
  snprintf(b, sizeof(b), "%.0f W", w);
  lv_label_set_text(home_lbl, b);
  snprintf(b, sizeof(b), "%.0f", w);
  lv_label_set_text(big_lbl, b);
  lv_arc_set_value(arc, (int32_t) std::clamp(w, 0.0f, 3000.0f));
  // Verde hasta la mitad, ámbar hasta el 80 % y rojo a partir de ahí; gris si es un valor antiguo
  const uint32_t c = !fresh ? 0x6B7380 : (w >= 2400 ? 0xFF6B6B : (w >= 1500 ? 0xF5B841 : 0x8BD17C));
  lv_obj_set_style_arc_color(arc, lv_color_hex(c), LV_PART_INDICATOR);
  lv_obj_set_style_text_color(big_lbl, lv_color_hex(fresh ? 0xFFFFFF : 0x8A93A0), LV_PART_MAIN);
  lv_obj_set_style_text_color(home_lbl, lv_color_hex(fresh ? 0xFFFFFF : 0x8A93A0), LV_PART_MAIN);
  if (fresh)
    snprintf(b, sizeof(b), "Dispoñible %.1f kW", std::max(0.0f, 3.0f - v));
  else
    snprintf(b, sizeof(b), "Sen datos: último valor");
  for (char *ch = b; *ch; ch++)
    if (*ch == '.')
      *ch = ',';
  lv_label_set_text(free_lbl, b);
}

// Fecha en gallego: "xoves, 15 de outubro"
inline std::string date_text(const esphome::ESPTime &t) {
  static const char *const DAYS[] = {"domingo", "luns", "martes", "mércores", "xoves", "venres", "sábado"};
  static const char *const MONTHS[] = {"xaneiro", "febreiro", "marzo",    "abril",   "maio",     "xuño",
                                       "xullo",   "agosto",   "setembro", "outubro", "novembro", "decembro"};
  if (!t.is_valid())
    return "";
  char buf[48];
  snprintf(buf, sizeof(buf), "%s, %d de %s", DAYS[t.day_of_week - 1], t.day_of_month, MONTHS[t.month - 1]);
  return buf;
}
inline std::string greeting(const esphome::ESPTime &t) {
  if (!t.is_valid())
    return "Ola";
  if (t.hour >= 6 && t.hour < 13)
    return "Bos días";
  if (t.hour >= 13 && t.hour < 21)
    return "Boas tardes";
  return "Boas noites";
}

// Cronómetro de redibujado: guarda el máximo desde la última lectura (sensor de diagnóstico)
inline uint32_t refr_start_ms = 0;
inline uint32_t refr_max_ms = 0;
inline uint32_t flush_start_us = 0, flush_sum_us = 0, flush_max_ms = 0;
inline void refr_cb(lv_event_t *e) {
  const lv_event_code_t code = lv_event_get_code(e);
  if (code == LV_EVENT_REFR_START) {
    refr_start_ms = esphome::millis();
    flush_sum_us = 0;
  } else if (code == LV_EVENT_FLUSH_START) {
    flush_start_us = esphome::micros();
  } else if (code == LV_EVENT_FLUSH_FINISH) {
    flush_sum_us += esphome::micros() - flush_start_us;
  } else if (code == LV_EVENT_REFR_READY) {
    const uint32_t total = esphome::millis() - refr_start_ms;
    if (total > refr_max_ms) {
      refr_max_ms = total;
      flush_max_ms = flush_sum_us / 1000;
    }
  }
}
inline void install_timing() {
  lv_display_t *d = lv_display_get_default();
  lv_display_add_event_cb(d, refr_cb, LV_EVENT_ALL, nullptr);
  lv_draw_buf_t *b = lv_display_get_buf_active(d);
  if (b != nullptr)
    ESP_LOGI("panel", "Búfer de dibujo: %u bytes en %s", (unsigned) b->data_size,
             esp_ptr_external_ram(b->data) ? "PSRAM" : "RAM interna");
}
inline float take_refr_max() {
  const float v = refr_max_ms;
  if (v > 0)
    ESP_LOGI("panel", "Redibujado %u ms (copia a pantalla %u ms)", (unsigned) refr_max_ms, (unsigned) flush_max_ms);
  refr_max_ms = 0;
  return v;
}

}  // namespace panel

inline panel::Spark sp_temp, sp_hum, sp_power;
