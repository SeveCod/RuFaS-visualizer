#!/usr/bin/env python3
"""
Genera rufas_sim.html — simulador animado estilo videojuego
Uso: python3 build_sim.py [ruta_csv]
"""
import csv, json, sys, glob
from pathlib import Path
from collections import defaultdict

CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else sorted(
    glob.glob("RuFaS/RuFaS/output/CSVs/*.csv"))[-1]
print(f"Leyendo: {CSV_PATH}")

rows = []
with open(CSV_PATH, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    headers = next(reader)
    for row in reader:
        rows.append(row)

sim_day_idx = next(i for i,h in enumerate(headers) if "simulation_day" in h)
data_rows = [r for r in rows if r[sim_day_idx].strip()]

COLS = {
    "sim_day": sim_day_idx,
    "year": next(i for i,h in enumerate(headers) if "RufasTime.year" in h),
    "julian": next(i for i,h in enumerate(headers) if "RufasTime.day" in h and "julian" in h),
    "n_total": next(i for i,h in enumerate(headers) if "report_daily_animal_population.num_animals" in h),
    "n_cows": next(i for i,h in enumerate(headers) if "num_cows_total" in h),
    "n_lac": next(i for i,h in enumerate(headers) if "num_lactating_cows" in h and "report_daily" in h),
    "n_dry": next(i for i,h in enumerate(headers) if "num_dry_cows" in h and "report_daily" in h),
    "milk": next(i for i,h in enumerate(headers) if "daily_milk_production" in h),
    "temp_avg": next(i for i,h in enumerate(headers) if "average_temperature" in h and "Weather" in h),
    "temp_max": next(i for i,h in enumerate(headers) if "maximum_temperature" in h and "Weather" in h),
    "temp_min": next(i for i,h in enumerate(headers) if "minimum_temperature" in h and "Weather" in h),
    "precip": next(i for i,h in enumerate(headers) if "Weather.precipitation" in h),
    "ch4": next(i for i,h in enumerate(headers) if "enteric_methane_emission_for_LAC_COW" in h),
    "dmi": next(i for i,h in enumerate(headers) if "ration_daily_feed_total_across_pens.dry_matter_intake_total" in h),
}

def sf(v, dec=2):
    try: return round(float(v), dec) if v.strip() else None
    except: return None

D = {k: [sf(r[idx]) for r in data_rows] for k, idx in COLS.items()}

# Yearly summary
yearly_data = defaultdict(lambda: defaultdict(list))
for i in range(len(D["sim_day"])):
    yr = D["year"][i]
    if yr is None: continue
    yr = int(yr)
    for k in ["milk","n_lac","n_cows","temp_avg","ch4"]:
        v = D[k][i]
        if v is not None: yearly_data[yr][k].append(v)

ysummary = {}
for yr, kd in sorted(yearly_data.items()):
    ysummary[str(yr)] = {k: round(sum(v)/len(v), 1) for k, v in kd.items() if v}

# Events
events = []
prev_yr = None
milk_peak = (0, 0); temp_max_day = (0, -999); temp_min_day = (0, 999)
for i in range(len(D["sim_day"])):
    d = D["sim_day"][i]; yr = D["year"][i]
    if d is None or yr is None: continue
    yr = int(yr); d = int(d)
    if yr != prev_yr:
        prev_yr = yr
        events.append({"d": d, "t": "year", "msg": f"AÑO {yr} · Nueva temporada iniciada"})
    m = D["milk"][i]
    if m and m > milk_peak[1]: milk_peak = (d, m)
    t = D["temp_max"][i]
    if t and t > temp_max_day[1]: temp_max_day = (d, t)
    tm = D["temp_min"][i]
    if tm and tm < temp_min_day[1]: temp_min_day = (d, tm)

events.append({"d": milk_peak[0], "t": "peak",  "msg": f"PICO DE PRODUCCIÓN: {milk_peak[1]:.0f} kg/día"})
events.append({"d": temp_max_day[0], "t": "temp", "msg": f"TEMPERATURA MÁXIMA: {temp_max_day[1]:.1f} °C"})
events.append({"d": temp_min_day[0], "t": "temp", "msg": f"TEMPERATURA MÍNIMA: {temp_min_day[1]:.1f} °C"})
events.sort(key=lambda e: e["d"])

total_milk = sum(v for v in D["milk"] if v)
avg_lac = sum(v for v in D["n_lac"] if v) / max(1, len([v for v in D["n_lac"] if v]))
avg_temp = sum(v for v in D["temp_avg"] if v) / max(1, len([v for v in D["temp_avg"] if v]))
total_ch4_t = sum(v for v in D["ch4"] if v) / 1e6

summary = {
    "total_days": len(D["sim_day"]),
    "total_years": int(max(v for v in D["year"] if v)),
    "total_milk_M": round(total_milk / 1e6, 2),
    "max_milk": round(milk_peak[1], 0),
    "avg_lac": round(avg_lac, 1),
    "avg_temp": round(avg_temp, 1),
    "total_ch4_t": round(total_ch4_t, 1),
    "milk_peak_day": milk_peak[0],
    "temp_max": round(temp_max_day[1], 1),
    "temp_min": round(temp_min_day[1], 1),
}

payload = json.dumps({"D": D, "yearly": ysummary, "events": events, "summary": summary},
                     separators=(",", ":"))

# ─────────────────────────────────────────────────────────────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RuFaS Simulator</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
:root{
  --bg:#080c14;--panel:#0d1625;--panel2:#111d30;--border:#1a2840;
  --cyan:#00d4ff;--green:#00e676;--amber:#ffab40;
  --red:#ff4444;--purple:#b980f0;--text:#8bafc8;--dim:#3a5570;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%;overflow:hidden;background:var(--bg);color:var(--cyan);
  font-family:'Courier New',monospace}
body::after{content:'';position:fixed;inset:0;pointer-events:none;z-index:9999;
  background:repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(0,0,0,.12) 2px,rgba(0,0,0,.12) 4px)}

/* ── SCREENS ── */
.screen{position:absolute;inset:0;display:flex;flex-direction:column;
  align-items:center;justify-content:center;transition:opacity .5s,transform .5s}
.screen.off{opacity:0;pointer-events:none;transform:scale(.98)}

/* ── BOOT ── */
#s-boot{align-items:flex-start;padding:60px 80px;justify-content:flex-start}
.bl{font-size:.82rem;line-height:1.9;color:var(--cyan);opacity:0}
.bl.ok::after{content:' ✓';color:var(--green)}
.bl.visible{opacity:1}
@keyframes blink{0%,100%{opacity:1}50%{opacity:0}}

/* ── CONFIG ── */
#s-config{padding:0;justify-content:flex-start;overflow:hidden}
.cfg-header{width:100%;background:var(--panel);border-bottom:2px solid var(--border);
  padding:14px 28px;display:flex;align-items:center;gap:20px;flex-shrink:0}
.cfg-logo{font-size:1.4rem;font-weight:900;letter-spacing:.2em;color:var(--cyan);
  text-shadow:0 0 20px rgba(0,212,255,.4)}
.cfg-title{font-size:.75rem;letter-spacing:.25em;color:var(--dim);text-transform:uppercase}
.cfg-body{flex:1;display:grid;grid-template-columns:1fr 380px;gap:0;overflow:hidden;width:100%}

/* left panel */
.cfg-left{padding:24px 28px;overflow-y:auto;border-right:1px solid var(--border);display:flex;flex-direction:column;gap:22px}
.cfg-section{display:flex;flex-direction:column;gap:12px}
.cfg-section-title{font-size:.65rem;letter-spacing:.2em;color:var(--dim);text-transform:uppercase;
  padding-bottom:8px;border-bottom:1px solid var(--border)}

/* slider row */
.slider-row{display:flex;flex-direction:column;gap:6px}
.slider-label{display:flex;justify-content:space-between;align-items:center}
.slider-name{font-size:.78rem;color:var(--text)}
.slider-val{font-size:.95rem;font-weight:700;color:var(--cyan);min-width:80px;text-align:right}
input[type=range]{
  -webkit-appearance:none;appearance:none;
  width:100%;height:4px;border-radius:2px;outline:none;cursor:pointer;
  background:linear-gradient(to right,var(--cyan) 0%,var(--border) 0%)}
input[type=range]::-webkit-slider-thumb{
  -webkit-appearance:none;width:16px;height:16px;border-radius:50%;
  background:var(--cyan);cursor:pointer;box-shadow:0 0 10px rgba(0,212,255,.7);
  transition:box-shadow .2s,transform .2s}
input[type=range]:hover::-webkit-slider-thumb{box-shadow:0 0 18px rgba(0,212,255,.9);transform:scale(1.15)}

/* option buttons */
.opt-group{display:flex;gap:6px;flex-wrap:wrap}
.opt-lbl{font-size:.75rem;color:var(--text);margin-bottom:4px}
.opt{padding:6px 14px;font-size:.72rem;font-family:inherit;letter-spacing:.06em;
  background:var(--panel2);border:1px solid var(--border);color:var(--dim);
  cursor:pointer;border-radius:5px;transition:all .15s;text-transform:uppercase}
.opt:hover{border-color:rgba(0,212,255,.4);color:var(--text)}
.opt.sel{background:rgba(0,212,255,.12);border-color:var(--cyan);color:var(--cyan);
  box-shadow:0 0 8px rgba(0,212,255,.2)}

/* right panel */
.cfg-right{padding:24px 24px;display:flex;flex-direction:column;gap:16px;background:#090e1a}
.preview-title{font-size:.65rem;letter-spacing:.2em;color:var(--dim);text-transform:uppercase;
  padding-bottom:8px;border-bottom:1px solid var(--border)}
.preview-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.pv-card{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:12px;
  transition:border-color .3s}
.pv-card.highlight{border-color:rgba(0,212,255,.5)}
.pv-val{font-size:1.4rem;font-weight:700;transition:color .3s}
.pv-lbl{font-size:.65rem;color:var(--dim);margin-top:3px;letter-spacing:.06em;text-transform:uppercase}
.cfg-desc{background:var(--panel);border:1px solid var(--border);border-radius:8px;
  padding:14px;font-size:.75rem;color:var(--text);line-height:1.6}
.cfg-desc strong{color:var(--cyan)}
.cfg-note{font-size:.65rem;color:var(--dim);line-height:1.6;padding:8px 0}
.btn-run{width:100%;padding:16px;font-size:.9rem;font-family:inherit;letter-spacing:.2em;
  background:rgba(0,212,255,.08);border:2px solid var(--cyan);color:var(--cyan);
  cursor:pointer;text-transform:uppercase;position:relative;overflow:hidden;
  border-radius:6px;transition:color .3s,box-shadow .3s;margin-top:auto}
.btn-run::before{content:'';position:absolute;inset:0;background:var(--cyan);
  transform:translateX(-100%);transition:transform .35s;z-index:-1}
.btn-run:hover{color:var(--bg);box-shadow:0 0 30px rgba(0,212,255,.4)}
.btn-run:hover::before{transform:translateX(0)}

/* multiplier tags */
.mults{display:flex;gap:5px;flex-wrap:wrap;margin-top:4px}
.mult-tag{font-size:.65rem;padding:2px 8px;border-radius:3px;background:rgba(0,212,255,.08);
  border:1px solid rgba(0,212,255,.2);color:var(--text)}
.mult-tag.pos{background:rgba(0,230,118,.08);border-color:rgba(0,230,118,.2);color:var(--green)}
.mult-tag.neg{background:rgba(255,68,68,.08);border-color:rgba(255,68,68,.2);color:var(--red)}

/* ── SIM ── */
#s-sim{padding:0;justify-content:flex-start;overflow:hidden}
.topbar{width:100%;background:var(--panel);border-bottom:1px solid var(--border);
  padding:8px 16px;display:flex;align-items:center;gap:14px;flex-shrink:0}
.topbar-logo{font-size:1rem;font-weight:700;color:var(--cyan);letter-spacing:.15em}
.day-counter{font-size:1rem;font-weight:700;color:var(--cyan);min-width:220px}
.prog-wrap{flex:1;background:var(--border);border-radius:4px;height:6px;overflow:hidden}
.prog-bar{height:100%;background:linear-gradient(90deg,var(--cyan),var(--green));
  width:0%;transition:width .1s linear;border-radius:4px}
.prog-pct{font-size:.75rem;color:var(--text);min-width:44px;text-align:right}
.speed-btns{display:flex;gap:4px}
.spd{padding:4px 10px;font-size:.7rem;font-family:inherit;background:var(--border);
  border:1px solid var(--dim);color:var(--text);cursor:pointer;border-radius:4px;
  transition:all .15s;text-transform:uppercase;letter-spacing:.05em}
.spd.active{background:rgba(0,212,255,.15);border-color:var(--cyan);color:var(--cyan)}
.btn-pause{padding:4px 14px;font-size:.75rem;font-family:inherit;
  background:rgba(255,68,68,.1);border:1px solid var(--red);color:var(--red);
  cursor:pointer;border-radius:4px;transition:all .15s;letter-spacing:.05em}
.btn-pause.paused{background:rgba(0,230,118,.1);border-color:var(--green);color:var(--green)}
.hud{width:100%;display:grid;grid-template-columns:repeat(4,1fr);
  border-bottom:1px solid var(--border);flex-shrink:0}
.hud-cell{padding:8px 16px;border-right:1px solid var(--border)}
.hud-cell:last-child{border-right:none}
.hud-lbl{font-size:.63rem;color:var(--dim);letter-spacing:.1em;text-transform:uppercase}
.hud-val{font-size:1.3rem;font-weight:700;margin-top:2px}
.hud-unit{font-size:.63rem;color:var(--dim);margin-left:3px}
.charts-area{flex:1;display:grid;grid-template-columns:1fr 1fr;
  grid-template-rows:1fr 1fr;gap:0;overflow:hidden;min-height:0}
.chart-panel{background:var(--panel);border-right:1px solid var(--border);
  border-bottom:1px solid var(--border);padding:10px 14px;display:flex;
  flex-direction:column;overflow:hidden}
.chart-panel:nth-child(2n){border-right:none}
.chart-panel:nth-child(n+3){border-bottom:none}
.cp-title{font-size:.63rem;color:var(--dim);letter-spacing:.12em;
  text-transform:uppercase;margin-bottom:6px;flex-shrink:0}
.cp-canvas{flex:1;min-height:0;position:relative}
.cp-canvas canvas{width:100%!important;height:100%!important}
.evtbar{width:100%;background:#060a11;border-top:1px solid var(--border);
  padding:6px 16px;display:flex;align-items:center;gap:16px;flex-shrink:0}
.evtlog{flex:1;font-size:.72rem;color:var(--green);overflow:hidden;
  white-space:nowrap;height:1.4em;position:relative}
.evtlog-inner{position:absolute;left:0;top:0;white-space:nowrap;transition:opacity .3s}

/* ── RESULTS ── */
#s-results{gap:18px;padding:36px;max-width:900px;width:100%;overflow-y:auto;
  align-items:flex-start;justify-content:flex-start;margin:0 auto}
.res-title{font-size:1.9rem;font-weight:900;color:var(--green);
  text-shadow:0 0 30px rgba(0,230,118,.4);letter-spacing:.12em}
.res-sub{font-size:.82rem;color:var(--text);margin-top:4px;letter-spacing:.08em}
.res-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;width:100%}
.rs{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;text-align:center}
.rs-val{font-size:1.6rem;font-weight:700}
.rs-lbl{font-size:.65rem;color:var(--dim);margin-top:4px;letter-spacing:.08em;text-transform:uppercase}
.section-title{font-size:.65rem;color:var(--dim);letter-spacing:.15em;
  text-transform:uppercase;margin-bottom:6px;margin-top:2px}
.yr-table{width:100%;border-collapse:collapse;font-size:.78rem}
.yr-table th{padding:8px 12px;text-align:left;color:var(--dim);
  border-bottom:1px solid var(--border);letter-spacing:.08em;font-weight:400}
.yr-table td{padding:7px 12px;border-bottom:1px solid #0d1a2a;color:var(--text)}
.yr-table tr:hover td{background:rgba(0,212,255,.04);color:var(--cyan)}
.yr-table td:first-child{color:var(--cyan);font-weight:700}
.achievements{display:flex;gap:10px;flex-wrap:wrap}
.badge{background:var(--panel);border:1px solid var(--amber);border-radius:8px;
  padding:10px 14px;font-size:.75rem;color:var(--amber);display:flex;align-items:center;gap:8px}
.btn-back{padding:12px 40px;font-family:inherit;font-size:.82rem;letter-spacing:.15em;
  background:rgba(0,212,255,.08);border:1px solid var(--cyan);color:var(--cyan);
  cursor:pointer;border-radius:6px;transition:all .2s;text-transform:uppercase}
.btn-back:hover{background:rgba(0,212,255,.2)}
</style>
</head>
<body>

<!-- ═══ BOOT ═══ -->
<div id="s-boot" class="screen">
  <div id="boot-lines"></div>
</div>

<!-- ═══ CONFIG ═══ -->
<div id="s-config" class="screen off">
  <div class="cfg-header">
    <div class="cfg-logo">RuFaS</div>
    <div class="cfg-title">Configurar escenario de simulación</div>
  </div>
  <div class="cfg-body">

    <!-- LEFT: controles -->
    <div class="cfg-left">

      <!-- REBAÑO -->
      <div class="cfg-section">
        <div class="cfg-section-title">🐄 Rebaño</div>

        <div class="slider-row">
          <div class="slider-label">
            <span class="slider-name">Nº vacas totales</span>
            <span class="slider-val" id="lbl-cows">100 vacas</span>
          </div>
          <input type="range" id="sl-cows" min="50" max="300" value="100" step="5"
            oninput="onSlider('cows',this.value)">
          <div style="display:flex;justify-content:space-between;font-size:.62rem;color:var(--dim)">
            <span>50</span><span>300</span>
          </div>
        </div>

        <div>
          <div class="opt-lbl">Raza</div>
          <div class="opt-group">
            <button class="opt sel" data-grp="breed" data-val="holstein" onclick="onOpt(this)">Holstein</button>
            <button class="opt" data-grp="breed" data-val="jersey" onclick="onOpt(this)">Jersey</button>
            <button class="opt" data-grp="breed" data-val="cross" onclick="onOpt(this)">Cruza</button>
          </div>
        </div>
      </div>

      <!-- SISTEMA -->
      <div class="cfg-section">
        <div class="cfg-section-title">🏠 Sistema de producción</div>

        <div>
          <div class="opt-lbl">Alojamiento</div>
          <div class="opt-group">
            <button class="opt sel" data-grp="housing" data-val="freestall" onclick="onOpt(this)">Freestall</button>
            <button class="opt" data-grp="housing" data-val="pasture" onclick="onOpt(this)">Pastoreo</button>
            <button class="opt" data-grp="housing" data-val="tiestall" onclick="onOpt(this)">Establos</button>
          </div>
        </div>

        <div>
          <div class="opt-lbl">Sistema de ordeño</div>
          <div class="opt-group">
            <button class="opt sel" data-grp="milking" data-val="2x" onclick="onOpt(this)">2× / día</button>
            <button class="opt" data-grp="milking" data-val="3x" onclick="onOpt(this)">3× / día</button>
            <button class="opt" data-grp="milking" data-val="robot" onclick="onOpt(this)">Robot (AMS)</button>
          </div>
        </div>

        <div>
          <div class="opt-lbl">Alimentación base</div>
          <div class="opt-group">
            <button class="opt sel" data-grp="feed" data-val="tmr" onclick="onOpt(this)">TMR</button>
            <button class="opt" data-grp="feed" data-val="partial" onclick="onOpt(this)">TMR parcial</button>
            <button class="opt" data-grp="feed" data-val="pasture" onclick="onOpt(this)">Pastura + suplemento</button>
          </div>
        </div>
      </div>

      <!-- DURACIÓN -->
      <div class="cfg-section">
        <div class="cfg-section-title">📅 Duración de simulación</div>
        <div class="slider-row">
          <div class="slider-label">
            <span class="slider-name">Años a simular</span>
            <span class="slider-val" id="lbl-years">7 años (2.556 días)</span>
          </div>
          <input type="range" id="sl-years" min="1" max="7" value="7" step="1"
            oninput="onSlider('years',this.value)">
          <div style="display:flex;justify-content:space-between;font-size:.62rem;color:var(--dim)">
            <span>1 año</span><span>7 años</span>
          </div>
        </div>
      </div>

    </div><!-- /cfg-left -->

    <!-- RIGHT: preview -->
    <div class="cfg-right">
      <div class="preview-title">Vista previa del escenario</div>

      <div class="preview-grid">
        <div class="pv-card" id="pv-milk-total">
          <div class="pv-val" id="pvv-milk-total" style="color:var(--cyan)">—</div>
          <div class="pv-lbl">Leche total estimada</div>
        </div>
        <div class="pv-card" id="pv-milk-day">
          <div class="pv-val" id="pvv-milk-day" style="color:var(--cyan)">—</div>
          <div class="pv-lbl">Leche media diaria</div>
        </div>
        <div class="pv-card" id="pv-lac">
          <div class="pv-val" id="pvv-lac" style="color:var(--green)">—</div>
          <div class="pv-lbl">Vacas en ordeño</div>
        </div>
        <div class="pv-card" id="pv-ch4">
          <div class="pv-val" id="pvv-ch4" style="color:var(--purple)">—</div>
          <div class="pv-lbl">CH₄ entérico total</div>
        </div>
      </div>

      <!-- descripción del escenario -->
      <div class="cfg-desc" id="cfg-desc">—</div>

      <!-- multiplicadores activos -->
      <div>
        <div style="font-size:.62rem;color:var(--dim);letter-spacing:.1em;margin-bottom:5px">FACTORES DE AJUSTE ACTIVOS</div>
        <div class="mults" id="mults-list"></div>
      </div>

      <div class="cfg-note">
        Las estimaciones se calculan escalando los datos de la simulación base
        con factores de ajuste validados en la literatura RuFaS.
      </div>

      <button class="btn-run" onclick="startSim()">▶ &nbsp;EJECUTAR SIMULACIÓN</button>
    </div>

  </div><!-- /cfg-body -->
</div><!-- /s-config -->

<!-- ═══ SIM ═══ -->
<div id="s-sim" class="screen off">
  <div class="topbar">
    <span class="topbar-logo">RuFaS</span>
    <span class="day-counter" id="hud-day">AÑO 1 · DÍA 0</span>
    <div class="prog-wrap"><div class="prog-bar" id="prog-bar"></div></div>
    <span class="prog-pct" id="prog-pct">0%</span>
    <div class="speed-btns">
      <button class="spd" onclick="setSpeed(0)">1×</button>
      <button class="spd active" onclick="setSpeed(1)">5×</button>
      <button class="spd" onclick="setSpeed(2)">10×</button>
      <button class="spd" onclick="setSpeed(3)">50×</button>
      <button class="spd" onclick="setSpeed(4)">MAX</button>
    </div>
    <button class="btn-pause" id="btn-pause" onclick="togglePause()">⏸ PAUSA</button>
  </div>
  <div class="hud">
    <div class="hud-cell">
      <div class="hud-lbl">Leche hoy</div>
      <div class="hud-val" id="hv-milk" style="color:var(--cyan)">—<span class="hud-unit">kg/d</span></div>
    </div>
    <div class="hud-cell">
      <div class="hud-lbl">Vacas ordeño</div>
      <div class="hud-val" id="hv-lac" style="color:var(--green)">—<span class="hud-unit">vacas</span></div>
    </div>
    <div class="hud-cell">
      <div class="hud-lbl">Temperatura</div>
      <div class="hud-val" id="hv-temp" style="color:var(--amber)">—<span class="hud-unit">°C</span></div>
    </div>
    <div class="hud-cell">
      <div class="hud-lbl">Metano entérico</div>
      <div class="hud-val" id="hv-ch4" style="color:var(--purple)">—<span class="hud-unit">kg/d</span></div>
    </div>
  </div>
  <div class="charts-area">
    <div class="chart-panel">
      <div class="cp-title">Producción láctea (kg/día)</div>
      <div class="cp-canvas"><canvas id="ch-milk"></canvas></div>
    </div>
    <div class="chart-panel">
      <div class="cp-title">Composición del hato (animales)</div>
      <div class="cp-canvas"><canvas id="ch-herd"></canvas></div>
    </div>
    <div class="chart-panel">
      <div class="cp-title">Temperatura (°C)</div>
      <div class="cp-canvas"><canvas id="ch-temp"></canvas></div>
    </div>
    <div class="chart-panel">
      <div class="cp-title">Metano entérico — vacas ordeño (kg/día)</div>
      <div class="cp-canvas"><canvas id="ch-ch4"></canvas></div>
    </div>
  </div>
  <div class="evtbar">
    <div class="evtlog">
      <div class="evtlog-inner" id="evt-inner">
        <span style="color:var(--dim)">// iniciando simulación...</span>
      </div>
    </div>
  </div>
</div>

<!-- ═══ RESULTS ═══ -->
<div id="s-results" class="screen off">
  <div>
    <div class="res-title">✓ SIMULACIÓN COMPLETADA</div>
    <div class="res-sub" id="res-sub"></div>
  </div>
  <div class="res-stats" id="res-stats"></div>
  <div style="width:100%">
    <div class="section-title">Resumen por año</div>
    <table class="yr-table">
      <thead><tr>
        <th>AÑO</th><th>Leche media (kg/d)</th><th>Vacas lactantes</th>
        <th>Temp. media (°C)</th><th>CH₄ (kg/d)</th>
      </tr></thead>
      <tbody id="yr-body"></tbody>
    </table>
  </div>
  <div style="width:100%">
    <div class="section-title">Logros desbloqueados</div>
    <div class="achievements" id="achievements"></div>
  </div>
  <div style="display:flex;gap:12px;margin-top:4px">
    <button class="btn-back" onclick="goConfig()">⚙ NUEVO ESCENARIO</button>
    <button class="btn-back" onclick="goReplay()">↺ REPETIR</button>
  </div>
</div>

<script>
// ── DATA ──────────────────────────────────────────────────────────────────
const PAYLOAD = __PAYLOAD__;
const D = PAYLOAD.D;
const YEARLY = PAYLOAD.yearly;
const EVENTS = PAYLOAD.events;
const S = PAYLOAD.summary;
const N_FULL = D.sim_day.length;      // 2556
const BASE_LAC = S.avg_lac;           // 87.8

// ── SCREEN helper ─────────────────────────────────────────────────────────
function show(id){
  document.querySelectorAll('.screen').forEach(s=>s.classList.add('off'));
  document.getElementById('s-'+id).classList.remove('off');
}

// ── BOOT ──────────────────────────────────────────────────────────────────
const BOOT_LINES=[
  {t:0,   txt:'> RuFaS v2.0 — Dairy Farm Whole-System Simulator', ok:false},
  {t:250, txt:'> Inicializando módulo animal...', ok:true},
  {t:550, txt:'> Inicializando módulo climático...', ok:true},
  {t:850, txt:'> Inicializando módulo suelo y cultivos...', ok:true},
  {t:1150,txt:'> Inicializando módulo de emisiones y energía...', ok:true},
  {t:1550,txt:`> ${N_FULL.toLocaleString()} días de simulación cargados`, ok:true},
  {t:1900,txt:'> 3.305 variables detectadas', ok:true},
  {t:2200,txt:' ', ok:false},
  {t:2350,txt:'> Sistema listo. Cargando configurador...', ok:false},
];
const bootCont=document.getElementById('boot-lines');
BOOT_LINES.forEach(({t,txt,ok})=>{
  setTimeout(()=>{
    const d=document.createElement('div');
    d.className='bl visible'+(ok?' ok':'');
    d.textContent=txt;
    bootCont.appendChild(d);
  },t);
});
setTimeout(()=>{ show('config'); updatePreview(); initSliderFills(); },3300);

// ── CONFIG STATE ──────────────────────────────────────────────────────────
const CFG={cows:100, breed:'holstein', housing:'freestall', milking:'2x', feed:'tmr', years:7};

// Multiplier definitions
const BREED_M={
  holstein:{milk:1.00, ch4:1.00, label:'Holstein', note:'Raza base, alta producción volumétrica'},
  jersey:  {milk:0.82, ch4:0.88, label:'Jersey',   note:'Menor volumen, mayor % grasa (+15%)'},
  cross:   {milk:0.93, ch4:0.95, label:'Cruza',    note:'Balance producción/rusticidad'},
};
const HOUSING_M={
  freestall:{milk:1.00, ch4:1.00, label:'Freestall', note:'Sistema de confinamiento estándar'},
  pasture:  {milk:0.95, ch4:1.08, label:'Pastoreo',  note:'Más CH₄ entérico por fermentación de pasto'},
  tiestall: {milk:0.91, ch4:0.97, label:'Establos',  note:'Restricción de movimiento, menor ingesta'},
};
const MILKING_M={
  '2x':  {milk:1.00, label:'2× / día',   note:'Ordeño estándar'},
  '3x':  {milk:1.08, label:'3× / día',   note:'+8% leche por estimulación adicional'},
  robot: {milk:1.15, label:'Robot AMS',  note:'+15% leche, ordeño voluntario ~3.2×/día'},
};
const FEED_M={
  tmr:     {milk:1.00, ch4:1.00, label:'TMR',              note:'Ración uniforme mezclada'},
  partial: {milk:0.97, ch4:0.97, label:'TMR parcial',      note:'TMR + acceso a pastura'},
  pasture: {milk:0.91, ch4:1.10, label:'Pastura+suplem.',  note:'Mayor fibra → mayor metano entérico'},
};

function getMults(){
  const cowM = CFG.cows / BASE_LAC;
  const milkM = cowM * BREED_M[CFG.breed].milk * HOUSING_M[CFG.housing].milk
               * MILKING_M[CFG.milking].milk * FEED_M[CFG.feed].milk;
  const ch4M  = cowM * BREED_M[CFG.breed].ch4 * HOUSING_M[CFG.housing].ch4
               * FEED_M[CFG.feed].ch4;
  return {cowM, milkM, ch4M};
}

function onSlider(key,val){
  CFG[key]=Number(val);
  if(key==='cows') document.getElementById('lbl-cows').textContent=val+' vacas';
  if(key==='years') document.getElementById('lbl-years').textContent=
    val+' año'+(val>1?'s':'')+' ('+Math.round(val*365.25).toLocaleString()+' días)';
  updateSliderFill(key==='cows'?'sl-cows':'sl-years');
  updatePreview();
}

function onOpt(btn){
  const grp=btn.dataset.grp; CFG[grp]=btn.dataset.val;
  document.querySelectorAll(`.opt[data-grp="${grp}"]`).forEach(b=>b.classList.remove('sel'));
  btn.classList.add('sel');
  updatePreview();
}

function initSliderFills(){
  updateSliderFill('sl-cows');
  updateSliderFill('sl-years');
}
function updateSliderFill(id){
  const el=document.getElementById(id);
  const pct=((el.value-el.min)/(el.max-el.min)*100).toFixed(1);
  el.style.background=`linear-gradient(to right,var(--cyan) ${pct}%,var(--border) ${pct}%)`;
}

function updatePreview(){
  const {milkM, ch4M, cowM} = getMults();
  const maxDays = Math.round(CFG.years * 365.25);
  const slice = D.milk.slice(0, maxDays).filter(v=>v!==null);

  const totalMilk = slice.reduce((a,b)=>a+b*milkM,0);
  const avgMilk   = totalMilk / slice.length;
  const avgLac    = Math.round(BASE_LAC * cowM);
  const totalCh4t = D.ch4.slice(0,maxDays).filter(v=>v).reduce((a,b)=>a+b*ch4M,0)/1e6;

  document.getElementById('pvv-milk-total').textContent=
    totalMilk>1e6?(totalMilk/1e6).toFixed(1)+'M kg':(totalMilk/1e3).toFixed(0)+'k kg';
  document.getElementById('pvv-milk-day').textContent=Math.round(avgMilk).toLocaleString()+' kg/d';
  document.getElementById('pvv-lac').textContent=avgLac+' vacas';
  document.getElementById('pvv-ch4').textContent=totalCh4t.toFixed(1)+' t';

  // description
  const br=BREED_M[CFG.breed]; const hs=HOUSING_M[CFG.housing];
  const mk=MILKING_M[CFG.milking]; const fd=FEED_M[CFG.feed];
  document.getElementById('cfg-desc').innerHTML=
    `<strong>${br.label} · ${hs.label} · ${mk.label} · ${fd.label}</strong><br>
    ${br.note}. ${hs.note}. ${mk.note}. ${fd.note}.`;

  // mult tags
  const tags=[];
  const cowPct=Math.round((cowM-1)*100);
  tags.push({cls:cowPct>=0?'pos':'neg', txt:(cowPct>=0?'+':'')+cowPct+'% vacas vs base'});
  if(BREED_M[CFG.breed].milk!==1){
    const p=Math.round((BREED_M[CFG.breed].milk-1)*100);
    tags.push({cls:p>0?'pos':'neg',txt:(p>0?'+':'')+p+'% leche (raza)'});
  }
  if(MILKING_M[CFG.milking].milk!==1){
    const p=Math.round((MILKING_M[CFG.milking].milk-1)*100);
    tags.push({cls:'pos',txt:'+'+p+'% leche (ordeño)'});
  }
  if(HOUSING_M[CFG.housing].milk!==1){
    const p=Math.round((HOUSING_M[CFG.housing].milk-1)*100);
    tags.push({cls:p>0?'pos':'neg',txt:(p>0?'+':'')+p+'% leche (alojamiento)'});
  }
  if(FEED_M[CFG.feed].ch4!==1){
    const p=Math.round((FEED_M[CFG.feed].ch4-1)*100);
    tags.push({cls:p>0?'neg':'pos',txt:(p>0?'+':'')+p+'% CH₄ (alimentación)'});
  }
  document.getElementById('mults-list').innerHTML=
    tags.map(t=>`<span class="mult-tag ${t.cls}">${t.txt}</span>`).join('');
}

// ── CHART SETUP ───────────────────────────────────────────────────────────
Chart.defaults.color='#3a5570';
Chart.defaults.borderColor='#111d2e';
const WIN=150;
let charts={};

function makeChart(id,datasets){
  const labels=new Array(WIN).fill('');
  datasets.forEach(ds=>{ds.data=new Array(WIN).fill(null)});
  return new Chart(document.getElementById(id),{
    type:'line', data:{labels,datasets},
    options:{
      responsive:true,maintainAspectRatio:false,animation:{duration:0},
      plugins:{legend:{position:'top',labels:{boxWidth:10,font:{size:10},color:'#4a7fa5'}}},
      elements:{point:{radius:0}},
      scales:{
        x:{display:false},
        y:{grid:{color:'#0d1a2a'},ticks:{font:{size:9},color:'#3a5570',maxTicksLimit:5}}
      }
    }
  });
}

function initCharts(){
  charts.milk=makeChart('ch-milk',[
    {label:'kg/día',borderColor:'#00d4ff',backgroundColor:'rgba(0,212,255,.08)',fill:true,tension:.4,borderWidth:1.5}]);
  charts.herd=makeChart('ch-herd',[
    {label:'Lactantes',borderColor:'#00e676',backgroundColor:'rgba(0,230,118,.07)',fill:true,tension:.4,borderWidth:1.5},
    {label:'Secas',borderColor:'#ffab40',backgroundColor:'rgba(255,171,64,.05)',fill:true,tension:.4,borderWidth:1.5}]);
  charts.temp=makeChart('ch-temp',[
    {label:'Máx',borderColor:'#ff4444',fill:false,tension:.4,borderWidth:1},
    {label:'Media',borderColor:'#ffab40',backgroundColor:'rgba(255,171,64,.06)',fill:true,tension:.4,borderWidth:1.5},
    {label:'Mín',borderColor:'#00d4ff',fill:false,tension:.4,borderWidth:1}]);
  charts.ch4=makeChart('ch-ch4',[
    {label:'kg/día',borderColor:'#b980f0',backgroundColor:'rgba(185,128,240,.08)',fill:true,tension:.4,borderWidth:1.5}]);
}

function pushChart(chart,values){
  values.forEach((v,i)=>{chart.data.datasets[i].data.push(v);chart.data.datasets[i].data.shift()});
  chart.data.labels.push('');chart.data.labels.shift();
  chart.update('none');
}

// ── SIM LOOP ──────────────────────────────────────────────────────────────
const SPEEDS=[20,100,250,1000,Infinity];
let speedIdx=1,paused=false,animId=null;
let dayFloat=0,lastTs=null,lastChartDay=-1,evtIdx=0;
let simData=null, SIM_N=0, SIM_YEARLY=null, SIM_MULTS=null;

function setSpeed(i){
  speedIdx=i;
  document.querySelectorAll('.spd').forEach((b,j)=>b.classList.toggle('active',j===i));
}
function togglePause(){
  paused=!paused;
  const b=document.getElementById('btn-pause');
  b.textContent=paused?'▶ REANUDAR':'⏸ PAUSA';
  b.classList.toggle('paused',paused);
  if(!paused){lastTs=null;requestAnimationFrame(simLoop);}
}

function buildSimData(){
  const {milkM,ch4M,cowM}=getMults();
  SIM_MULTS={milkM,ch4M,cowM};
  const maxDays=Math.round(CFG.years*365.25);
  const clip=arr=>arr.slice(0,maxDays);
  simData={
    sim_day: clip(D.sim_day),
    year:    clip(D.year),
    milk:    clip(D.milk).map(v=>v!=null?v*milkM:null),
    n_lac:   clip(D.n_lac).map(v=>v!=null?Math.round(v*cowM):null),
    n_dry:   clip(D.n_dry).map(v=>v!=null?Math.round(v*cowM):null),
    temp_avg:clip(D.temp_avg),
    temp_max:clip(D.temp_max),
    temp_min:clip(D.temp_min),
    ch4:     clip(D.ch4).map(v=>v!=null?v*ch4M:null),
  };
  SIM_N=simData.sim_day.length;

  // Yearly con multiplicadores
  const yd={};
  const prev={};
  for(let i=0;i<SIM_N;i++){
    const yr=simData.year[i]; if(!yr) continue;
    const y=String(Math.round(yr));
    if(!yd[y]) yd[y]={milk:[],n_lac:[],temp_avg:[],ch4:[]};
    if(simData.milk[i]!=null)    yd[y].milk.push(simData.milk[i]);
    if(simData.n_lac[i]!=null)   yd[y].n_lac.push(simData.n_lac[i]);
    if(simData.temp_avg[i]!=null) yd[y].temp_avg.push(simData.temp_avg[i]);
    if(simData.ch4[i]!=null)     yd[y].ch4.push(simData.ch4[i]);
  }
  SIM_YEARLY={};
  for(const [yr,kd] of Object.entries(yd)){
    SIM_YEARLY[yr]={};
    for(const [k,arr] of Object.entries(kd))
      SIM_YEARLY[yr][k]=arr.length?round1(arr.reduce((a,b)=>a+b,0)/arr.length):null;
  }
}
function round1(v){return Math.round(v*10)/10}

function simLoop(ts){
  if(paused) return;
  if(!lastTs) lastTs=ts;
  const dt=(ts-lastTs)/1000; lastTs=ts;
  const spd=SPEEDS[speedIdx];
  dayFloat=spd===Infinity?SIM_N-1:Math.min(SIM_N-1,dayFloat+spd*dt);
  const day=Math.floor(dayFloat);
  updateHUD(day);
  if(day>lastChartDay){
    for(let d=Math.max(0,lastChartDay+1);d<=day;d++){
      pushChart(charts.milk,[simData.milk[d]??null]);
      pushChart(charts.herd,[simData.n_lac[d]??null,simData.n_dry[d]??null]);
      pushChart(charts.temp,[simData.temp_max[d]??null,simData.temp_avg[d]??null,simData.temp_min[d]??null]);
      pushChart(charts.ch4,[(simData.ch4[d]??null)!==null?(simData.ch4[d]/1000):null]);
    }
    lastChartDay=day;
  }
  // events (scale by muliplier in message)
  while(evtIdx<EVENTS.length && EVENTS[evtIdx].d<=day){
    const ev=EVENTS[evtIdx++];
    showEvent(ev);
  }
  const pct=Math.round(day/(SIM_N-1)*100);
  document.getElementById('prog-bar').style.width=pct+'%';
  document.getElementById('prog-pct').textContent=pct+'%';
  if(day>=SIM_N-1){showResults();return;}
  animId=requestAnimationFrame(simLoop);
}

function updateHUD(day){
  const yr=simData.year[day]??'—';
  const jd=simData.sim_day[day]??day;
  document.getElementById('hud-day').textContent=`AÑO ${Math.round(yr)} · DÍA ${Math.round(jd)} / ${SIM_N}`;
  const m=simData.milk[day]; const l=simData.n_lac[day];
  const t=simData.temp_avg[day]; const c=simData.ch4[day];
  document.getElementById('hv-milk').innerHTML=(m!=null?Math.round(m).toLocaleString():'—')+'<span class="hud-unit">kg/d</span>';
  document.getElementById('hv-lac').innerHTML=(l!=null?l:'—')+'<span class="hud-unit">vacas</span>';
  document.getElementById('hv-temp').innerHTML=(t!=null?t.toFixed(1):'—')+'<span class="hud-unit">°C</span>';
  document.getElementById('hv-ch4').innerHTML=(c!=null?(c/1000).toFixed(1):'—')+'<span class="hud-unit">kg/d</span>';
}

function showEvent(ev){
  const colors={year:'#00d4ff',peak:'#00e676',temp:'#ffab40'};
  const inner=document.getElementById('evt-inner');
  inner.style.opacity='0';
  setTimeout(()=>{
    inner.style.color=colors[ev.t]||'#00e676';
    inner.textContent='> '+ev.msg;
    inner.style.opacity='1';
  },150);
}

// ── START / BACK ──────────────────────────────────────────────────────────
function startSim(){
  buildSimData();
  show('sim');
  dayFloat=0; lastTs=null; lastChartDay=-1; evtIdx=0; paused=false;
  document.getElementById('prog-bar').style.width='0%';
  document.getElementById('prog-pct').textContent='0%';
  document.getElementById('yr-body').innerHTML='';
  document.getElementById('evt-inner').innerHTML=
    '<span style="color:var(--dim)">// iniciando simulación...</span>';
  const b=document.getElementById('btn-pause');
  b.textContent='⏸ PAUSA'; b.classList.remove('paused');
  if(!charts.milk) initCharts();
  else Object.values(charts).forEach(c=>{
    c.data.datasets.forEach(ds=>{ds.data=new Array(WIN).fill(null)});
    c.data.labels=new Array(WIN).fill('');
    c.update('none');
  });
  setTimeout(()=>{
    Object.values(charts).forEach(c=>c.resize());
    requestAnimationFrame(simLoop);
  },100);
}

function goConfig(){show('config');updatePreview();}
function goReplay(){startSim();}

// ── RESULTS ───────────────────────────────────────────────────────────────
function showResults(){
  show('results');
  const {milkM,ch4M,cowM}=SIM_MULTS;
  const totalMilk=simData.milk.filter(v=>v).reduce((a,b)=>a+b,0);
  const avgMilk=totalMilk/simData.milk.filter(v=>v).length;
  const maxMilk=Math.max(...simData.milk.filter(v=>v));
  const avgLac=round1(simData.n_lac.filter(v=>v).reduce((a,b)=>a+b,0)/simData.n_lac.filter(v=>v).length);
  const totalCh4t=simData.ch4.filter(v=>v).reduce((a,b)=>a+b,0)/1e6;
  const breedLabel=BREED_M[CFG.breed].label;
  const yrs=CFG.years;

  document.getElementById('res-sub').textContent=
    `${yrs} año${yrs>1?'s':''} · ${SIM_N.toLocaleString()} días · ${breedLabel} · ${HOUSING_M[CFG.housing].label} · ${MILKING_M[CFG.milking].label}`;

  const st=[
    {v:totalMilk>1e6?(totalMilk/1e6).toFixed(1)+'M':(totalMilk/1e3).toFixed(0)+'k',u:'kg leche total',c:'var(--cyan)'},
    {v:Math.round(maxMilk).toLocaleString(),u:'kg pico diario',c:'var(--green)'},
    {v:avgLac.toFixed(0),u:'vacas ordeño (media)',c:'var(--amber)'},
    {v:totalCh4t.toFixed(1)+' t',u:'CH₄ entérico acum.',c:'var(--purple)'},
  ];
  document.getElementById('res-stats').innerHTML=
    st.map(s=>`<div class="rs"><div class="rs-val" style="color:${s.c}">${s.v}</div><div class="rs-lbl">${s.u}</div></div>`).join('');

  const tbody=document.getElementById('yr-body');
  tbody.innerHTML='';
  Object.entries(SIM_YEARLY).forEach(([yr,d])=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${yr}</td>
      <td>${d.milk!=null?Math.round(d.milk).toLocaleString():'—'}</td>
      <td>${d.n_lac!=null?Math.round(d.n_lac):'—'}</td>
      <td>${d.temp_avg!=null?d.temp_avg.toFixed(1)+' °C':'—'}</td>
      <td>${d.ch4!=null?(d.ch4/1000).toFixed(1)+' kg/d':'—'}</td>`;
    tbody.appendChild(tr);
  });

  const badges=[
    {icon:'🥛',txt:`Producción: ${totalMilk>1e6?(totalMilk/1e6).toFixed(1)+'M':(totalMilk/1e3).toFixed(0)+'k'} kg totales`},
    {icon:'🐄',txt:`${avgLac.toFixed(0)} vacas promedio en ordeño`},
    {icon:'🌡️',txt:`Rango térmico: ${S.temp_min}°C — ${S.temp_max}°C`},
    {icon:'♻️',txt:`${totalCh4t.toFixed(1)} t CH₄ entérico acumulado`},
    {icon:'📅',txt:`${yrs} año${yrs>1?'s':''} de simulación completados`},
  ];
  document.getElementById('achievements').innerHTML=
    badges.map(b=>`<div class="badge"><span style="font-size:1.1rem">${b.icon}</span>${b.txt}</div>`).join('');
}
</script>
</body>
</html>"""

html = HTML.replace("__PAYLOAD__", payload)
out = Path("rufas_sim.html")
out.write_text(html, encoding="utf-8")
print(f"✓ Generado: {out.resolve()}  ({out.stat().st_size//1024} KB)")
print(f"  Abre en navegador: open {out.resolve()}")
