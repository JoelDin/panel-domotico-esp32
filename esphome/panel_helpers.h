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

// Paleta: los valores vienen de palette.yaml (global pal_ready, al arrancar). Magenta = color sin asignar.
namespace pal {
inline uint32_t BG = 0xFF00FF, BLACK = 0xFF00FF, BTN = 0xFF00FF, FIXTURE = 0xFF00FF, WHITE = 0xFF00FF,
                TEXT = 0xFF00FF, TEXT_SOFT = 0xFF00FF, TEXT_SEC = 0xFF00FF, TEXT_DIM = 0xFF00FF,
                TEXT_OFF = 0xFF00FF, AMBER = 0xFF00FF, AMBER_SOFT = 0xFF00FF, BLUE = 0xFF00FF,
                BLUE_MID = 0xFF00FF, BLUE_CHIP = 0xFF00FF, BLUE_CHIP_OPEN = 0xFF00FF, ORANGE = 0xFF00FF,
                GREEN = 0xFF00FF, RED = 0xFF00FF, RED_FLASH = 0xFF00FF, RED_CHIP = 0xFF00FF, HA = 0xFF00FF;
}  // namespace pal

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
  P_HOME, P_LIGHTS, P_COVERS, P_CLIMATE, P_CAMERAS, P_METRICS, P_PLAN, P_AUTOMATIONS, P_FUEL, P_PHOTOS, P_COVER_DETAIL, P_SLEEP
};
constexpr size_t NAV_PAGES = 10;

// Muestra la página idx y, si está en la barra lateral, marca su botón
inline void go(esphome::lvgl::LvglComponent *lv, lv_obj_t *nav, size_t idx) {
  lv->show_page(idx, LV_SCR_LOAD_ANIM_NONE, 0);
  if (idx < NAV_PAGES)
    lv_buttonmatrix_set_button_ctrl(nav, idx, LV_BUTTONMATRIX_CTRL_CHECKED);
}

// ── Persianas: tabla común (la rellena cada persiana de devices.yaml al arrancar, ver cover.yaml) ──
// CONFIGURACIÓN DE LA CASA: las persianas (entidad, nombre, piso, orientación y luz de su sala) están en devices.yaml.
struct CoverInfo {
  const char *entity;
  const char *name;
  const char *floor;
  int16_t facing;  // grados hacia donde mira la ventana (para el sol)
  int8_t light;    // luz de la sala que se ve por la ventana (-1 = ninguna)
  int8_t light2;   // segunda luz que se ve (-1 = ninguna)
};
constexpr int MAX_COVERS = 16;
inline CoverInfo COVERS[MAX_COVERS]{};
inline int n_covers = 0;  // persianas registradas (índices 0..n_covers-1)
// Sensores de cada persiana
inline esphome::sensor::Sensor *cover_pos[MAX_COVERS]{};
inline esphome::text_sensor::TextSensor *cover_state[MAX_COVERS]{};

// Lo llama cada persiana de devices.yaml (global de cover.yaml) antes de que arranque nada
inline bool cover_register(int i, const CoverInfo &info, esphome::sensor::Sensor *pos,
                           esphome::text_sensor::TextSensor *state) {
  if (i < 0 || i >= MAX_COVERS)
    return false;
  COVERS[i] = info;
  cover_pos[i] = pos;
  cover_state[i] = state;
  n_covers = std::max(n_covers, i + 1);
  return true;
}

inline float pos_of(int i) {
  auto *s = (i >= 0 && i < n_covers) ? cover_pos[i] : nullptr;
  return (s != nullptr && s->has_state()) ? s->state : NAN;
}
inline bool unavailable(int i) {
  auto *t = (i >= 0 && i < n_covers) ? cover_state[i] : nullptr;
  return t != nullptr && t->has_state() && t->state == "unavailable";
}

// Estado legible ("Pechada", "Abriendo"…). Las persianas sin sensor de fin de carrera dan "unknown":
// se deduce de la posición.
inline std::string state_text(int i) {
  auto *t = (i >= 0 && i < n_covers) ? cover_state[i] : nullptr;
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

// Números con coma decimal (galego): 2.5 → "2,5"; NaN → "--"
inline std::string num_text(float v) {
  if (std::isnan(v))
    return "--";
  char b[16];
  snprintf(b, sizeof(b), v >= 100 ? "%.0f" : "%.1f", v);
  for (char *c = b; *c; c++)
    if (*c == '.')
      *c = ',';
  return b;
}
// Lista "p:a|b|c" (prefixo p: para que HA a garde como texto) → {"a", "b", "c"}
inline std::vector<std::string> split_list(const std::string &s, const char *prefix) {
  std::vector<std::string> out;
  const size_t pl = strlen(prefix);
  if (s.compare(0, pl, prefix) != 0)
    return out;
  size_t a = pl;
  while (a < s.size()) {
    size_t b = s.find('|', a);
    if (b == std::string::npos)
      b = s.size();
    if (b > a)
      out.push_back(s.substr(a, b - a));
    a = b + 1;
  }
  return out;
}
inline std::string litres_text(float v) { return std::isnan(v) ? std::string("--") : num_text(v) + " L"; }

// Objeto LVGL de un id de ESPHome: los widgets simples ya son lv_obj_t*; líneas, botoneras… lo envuelven
inline lv_obj_t *obj_of(lv_obj_t *o) { return o; }
template<typename T> inline lv_obj_t *obj_of(T *w) { return w->obj; }

// ── Plano: elementos que muestran luces y persianas (los enlaza el script plan_register, generado) ──
// Luces (las registra cada luz de devices.yaml al arrancar, ver light.yaml)
constexpr int MAX_LIGHTS = 16;
inline std::vector<lv_obj_t *> light_objs[MAX_LIGHTS];
inline bool light_on[MAX_LIGHTS]{};
inline bool light_interior[MAX_LIGHTS]{};  // cuenta en el resumen "luces acesas" del piso 1
inline int n_lights = 0;
inline bool light_register(int i, bool interior) {
  if (i < 0 || i >= MAX_LIGHTS)
    return false;
  light_interior[i] = interior;
  n_lights = std::max(n_lights, i + 1);
  return true;
}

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
inline std::vector<CoverView> cover_views[MAX_COVERS];

// Vista del plano (0 piso 1, 1 piso 2, 2 fachada), lado de la fachada que se ve y resumen en la columna
inline int plan_view = 0;
inline int fac_side = 0;
// Fachadas en el orden en que gira ▶: nombre, orientación y nombre corto para los botones ◀ ▶. Los rellena
// plan_register (plano_gen.yaml), que los genera tools/gen_plano.py desde FACADES
inline const char *FAC_NAME[4] = {"", "", "", ""};
inline const char *FAC_DIR[4] = {"", "", "", ""};
inline const char *FAC_SHORT[4] = {"", "", "", ""};
inline lv_obj_t *fac_views[4]{};
inline lv_obj_t *fac_prev_lbl = nullptr, *fac_next_lbl = nullptr;
// Resumen: grupos de la columna (luces, lado de la fachada, persianas) y sus textos
inline lv_obj_t *sum_light_box = nullptr, *sum_light_val = nullptr, *sum_cover_box = nullptr, *sum_cover_val = nullptr;
inline lv_obj_t *sum_side_box = nullptr, *sum_side_name = nullptr, *sum_side_dir = nullptr;
// Persianas de cada vista: piso 1, piso 2 y las cuatro fachadas (las rellena plan_register, generado)
constexpr int N_PLAN_VIEWS = 6;
inline std::vector<int8_t> view_covers[N_PLAN_VIEWS];

inline void plan_summary() {
  if (sum_cover_val == nullptr)
    return;
  const int v = plan_view < 2 ? plan_view : 2 + fac_side;
  int open = 0, total = 0;
  for (int c : view_covers[v]) {
    total++;
    const float p = pos_of(c);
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
    int on = 0, interior = 0;
    for (int i = 0; i < n_lights; i++) {
      if (!light_interior[i])
        continue;
      interior++;
      on += light_on[i] ? 1 : 0;
    }
    snprintf(b, sizeof(b), "%d/%d", on, interior);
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
  const int l = (detail >= 0 && detail < n_covers) ? COVERS[detail].light : -1;
  const int l2 = (detail >= 0 && detail < n_covers) ? COVERS[detail].light2 : -1;
  if ((l >= 0 && light_on[l]) || (l2 >= 0 && light_on[l2]))
    lv_obj_add_state(cd_glass, LV_STATE_CHECKED);
  else
    lv_obj_remove_state(cd_glass, LV_STATE_CHECKED);
}

// Luz encendida/apagada: marca (estado CHECKED) sus salas, lámparas y botones del plano
inline void set_light(int i, bool on) {
  if (i < 0 || i >= n_lights)
    return;
  light_on[i] = on;
  for (auto *o : light_objs[i]) {
    // Un elemento pode ser de varias luces (a ventá da cociña: teito e mesa): acendido se o está algunha
    bool lit = on;
    for (int j = 0; j < n_lights && !lit; j++)
      lit = light_on[j] && std::find(light_objs[j].begin(), light_objs[j].end(), o) != light_objs[j].end();
    if (lit)
      lv_obj_add_state(o, LV_STATE_CHECKED);
    else
      lv_obj_remove_state(o, LV_STATE_CHECKED);
  }
  detail_glass();
  plan_summary();
}

// Persiana: % en sus botones, color de la ventana y persiana dibujada en la fachada
inline void cover_refresh(int i) {
  if (i < 0 || i >= n_covers)
    return;
  const float p = pos_of(i);
  const bool off = unavailable(i);
  uint32_t bar = pal::FIXTURE, chip = pal::BTN;
  if (off) {
    bar = pal::RED;
    chip = pal::RED_CHIP;
  } else if (!std::isnan(p) && p >= 99) {
    bar = pal::BLUE;
    chip = pal::BLUE_CHIP_OPEN;
  } else if (!std::isnan(p) && p > 1) {
    bar = pal::BLUE_MID;
    chip = pal::BLUE_CHIP;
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
  if (sun_title == nullptr || detail < 0 || detail >= n_covers)
    return;
  const int facing = COVERS[detail].facing;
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
    icon = "\U000F0594", title = "É de noite", color = pal::TEXT_DIM;
  } else if (!on) {
    icon = "\U000F05A8", title = "Non lle dá o sol agora", color = pal::TEXT_SEC;
  } else if (!std::isnan(clouds) && clouds >= 80) {
    icon = "\U000F0590", title = "Sol tapado polas nubes", color = pal::TEXT_SOFT;
  } else if (!std::isnan(clouds) && clouds >= 50) {
    icon = "\U000F0595", title = "Dálle o sol a ratos", color = pal::AMBER_SOFT;
  } else {
    icon = "\U000F0599", title = "Dálle o sol agora", color = pal::AMBER;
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
// Límites de consumo (W). Valores por defecto: substitutions consumo_maximo_w / consumo_aviso_w (global
// pw_defaults en ha-data.yaml); luego los cambia HA (input_number.consumo_maximo / consumo_aviso).
inline float pw_max_w = NAN;    // máximo de la casa: escala de los arcos y "lo que queda"
inline float pw_alarm_w = NAN;  // aviso a pantalla completa con destellos
constexpr float PW_REARM_MARGIN_W = 300.0f;  // el aviso se rearma al bajar esto por debajo del umbral
inline float pw_amber_w() { return pw_max_w * 0.5f; }  // ámbar desde la mitad
inline float pw_red_w() { return pw_max_w * 0.8f; }    // rojo desde el 80 %
inline float pw_rearm_w() { return pw_alarm_w - PW_REARM_MARGIN_W; }
// Aplica un máximo nuevo a los arcos (escala) y a la etiqueta del extremo del arco de Métricas
inline void pw_limits_apply(lv_obj_t *arc_metrics, lv_obj_t *arc_sleep, lv_obj_t *max_lbl) {
  const int32_t m = (int32_t) lroundf(pw_max_w);
  lv_arc_set_range(arc_metrics, 0, m);
  lv_arc_set_range(arc_sleep, 0, m);
  char b[16];
  snprintf(b, sizeof(b), "%ld W", (long) m);
  lv_label_set_text(max_lbl, b);
}
inline std::string alarm_msg() {
  char b[96];
  snprintf(b, sizeof(b), "O máximo da casa son %.0f W: poden saltar os plomos. Apaga algún aparato.", pw_max_w);
  return b;
}
inline uint32_t pw_color(float w, bool fresh) {
  return !fresh ? pal::TEXT_OFF : (w >= pw_red_w() ? pal::RED : (w >= pw_amber_w() ? pal::AMBER : pal::GREEN));
}
// "1,2 kW": un decimal, redondeado (2,55 → 2,6 y no 2,5 por el float), coma decimal
inline void kw_text(char *b, size_t n, const char *prefix, float w) {
  if (!std::isfinite(w)) {
    snprintf(b, n, "%s-- kW", prefix);
    return;
  }
  snprintf(b, n, "%s%.1f kW", prefix, lroundf(w / 100.0f) / 10.0f);
  for (char *ch = b; *ch; ch++)
    if (*ch == '.')
      *ch = ',';
}

inline std::string alarm_text(float w) {
  char b[40];
  snprintf(b, sizeof(b), "Consumo moi alto: %.0f W", w);
  return b;
}

inline float power_last = NAN;
inline bool power_fresh = false;
inline void power_show(float kw, lv_obj_t *home_lbl, lv_obj_t *big_lbl, lv_obj_t *arc, lv_obj_t *free_lbl) {
  const bool fresh = !std::isnan(kw);
  if (fresh)
    power_last = kw;
  power_fresh = fresh;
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
  lv_arc_set_value(arc, (int32_t) std::clamp(w, 0.0f, pw_max_w));
  // Verde hasta la mitad, ámbar hasta el 80 % y rojo a partir de ahí; gris si es un valor antiguo
  lv_obj_set_style_arc_color(arc, lv_color_hex(pw_color(w, fresh)), LV_PART_INDICATOR);
  lv_obj_set_style_text_color(big_lbl, lv_color_hex(fresh ? pal::WHITE : pal::TEXT_DIM), LV_PART_MAIN);
  lv_obj_set_style_text_color(home_lbl, lv_color_hex(fresh ? pal::WHITE : pal::TEXT_DIM), LV_PART_MAIN);
  if (fresh)
    kw_text(b, sizeof(b), "Dispoñible ", std::max(0.0f, pw_max_w - w));
  else
    snprintf(b, sizeof(b), "Sen datos: último valor");
  lv_label_set_text(free_lbl, b);
}

// Pantalla de reposo: consumo actual y lo que queda hasta el máximo. Velocímetro como el de Métricas: se
// llena con lo consumido (el hueco hasta el final es lo que queda) y cambia de color igual; gris si es antiguo.
inline void sleep_power_show(lv_obj_t *arc, lv_obj_t *icon, lv_obj_t *now_lbl, lv_obj_t *free_lbl) {
  const float v = power_last;
  char b[32];
  if (std::isnan(v)) {
    lv_arc_set_value(arc, 0);
    lv_label_set_text(now_lbl, "--");
    lv_label_set_text(free_lbl, "Sen datos");
    lv_obj_set_style_text_color(free_lbl, lv_color_hex(pal::TEXT_OFF), LV_PART_MAIN);
    lv_obj_set_style_text_color(icon, lv_color_hex(pal::TEXT_OFF), LV_PART_MAIN);
    return;
  }
  const float w = v * 1000.0f;
  const float left = std::clamp(pw_max_w - w, 0.0f, pw_max_w);
  lv_arc_set_value(arc, (int32_t) std::clamp(w, 0.0f, pw_max_w));
  const uint32_t c = pw_color(w, power_fresh);
  lv_obj_set_style_arc_color(arc, lv_color_hex(c), LV_PART_INDICATOR);
  lv_obj_set_style_text_color(icon, lv_color_hex(c), LV_PART_MAIN);
  lv_obj_set_style_text_color(free_lbl, lv_color_hex(c), LV_PART_MAIN);
  lv_obj_set_style_text_color(now_lbl, lv_color_hex(power_fresh ? pal::WHITE : pal::TEXT_DIM), LV_PART_MAIN);
  snprintf(b, sizeof(b), "%.0f", w);
  lv_label_set_text(now_lbl, b);
  kw_text(b, sizeof(b), "Quedan ", left);
  lv_label_set_text(free_lbl, b);
}

// Aviso de consumo alto: la placa no tiene altavoz ni zumbador, así que llama la atención con destellos a
// pantalla completa (fondo del aviso) mientras está visible. Ritmo ~1,4 Hz (color / oscuro), por debajo de
// los 3 destellos/s que se consideran seguros para personas fotosensibles.
inline int pw_flash_step = 0;
inline void pw_flash(lv_obj_t *overlay, lv_obj_t *card) {
  if (lv_obj_has_flag(overlay, LV_OBJ_FLAG_HIDDEN)) {
    pw_flash_step = 0;
    return;
  }
  const uint32_t COLORS[] = {pal::WHITE, pal::RED_FLASH, pal::WHITE, pal::AMBER, pal::WHITE, pal::HA};
  const int n = sizeof(COLORS) / sizeof(COLORS[0]);
  const bool lit = (pw_flash_step % 2) == 0;
  const uint32_t c = COLORS[(pw_flash_step / 2) % n];
  lv_obj_set_style_bg_color(overlay, lv_color_hex(lit ? c : pal::BLACK), LV_PART_MAIN);
  lv_obj_set_style_bg_opa(overlay, lit ? LV_OPA_COVER : LV_OPA_70, LV_PART_MAIN);
  // El borde de la tarjeta también parpadea (rojo / blanco) para que se vea desde lejos
  lv_obj_set_style_border_color(card, lv_color_hex(lit ? pal::RED : pal::WHITE), LV_PART_MAIN);
  pw_flash_step++;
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
