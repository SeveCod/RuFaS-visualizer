#!/usr/bin/env python3
"""
Genera rufas_viz.html — visualizador estático RuFaS
Uso: python3 build_visualizer.py [ruta_al_csv]
"""
import csv, json, sys, glob, os
from pathlib import Path

# ── Localizar CSV ──────────────────────────────────────────────────────────────
if len(sys.argv) > 1:
    CSV_PATH = sys.argv[1]
else:
    pattern = "RuFaS/RuFaS/output/CSVs/*.csv"
    matches = sorted(glob.glob(pattern))
    if not matches:
        sys.exit("No se encontró CSV. Pasa la ruta como argumento.")
    CSV_PATH = matches[-1]  # el más reciente

print(f"Leyendo: {CSV_PATH}")

rows = []
with open(CSV_PATH, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    headers = next(reader)
    for row in reader:
        rows.append(row)

# ── Índice de columna de tiempo ───────────────────────────────────────────────
SIM_DAY_IDX = next(i for i, h in enumerate(headers) if "simulation_day" in h)
data_rows = [r for r in rows if r[SIM_DAY_IDX].strip()]
print(f"Filas de datos: {len(data_rows)}")

# ── Mapa de columnas clave ─────────────────────────────────────────────────────
COLS = {
    # tiempo
    "sim_day":  SIM_DAY_IDX,
    "year":     next(i for i,h in enumerate(headers) if "RufasTime.year" in h),
    "julian":   next(i for i,h in enumerate(headers) if "RufasTime.day" in h and "julian" in h),
    # población
    "n_total":       next(i for i,h in enumerate(headers) if "report_daily_animal_population.num_animals" in h),
    "n_cows_total":  next(i for i,h in enumerate(headers) if "num_cows_total" in h),
    "n_lactating":   next(i for i,h in enumerate(headers) if "num_lactating_cows" in h and "report_daily" in h),
    "n_dry":         next(i for i,h in enumerate(headers) if "num_dry_cows" in h and "report_daily" in h),
    "n_heifers":     next(i for i,h in enumerate(headers) if "num_heiferIs" in h and "report_daily" in h),
    "n_calves":      next(i for i,h in enumerate(headers) if "num_calves" in h and "report_daily" in h),
    # leche
    "milk_kg":        next(i for i,h in enumerate(headers) if "daily_milk_production" in h),
    "milk_fat_pct":   next(i for i,h in enumerate(headers) if "herd_milk_fat_percent" in h),
    "milk_protein_kg":next(i for i,h in enumerate(headers) if "herd_milk_protein_kg" in h),
    "milking_cows":   next(i for i,h in enumerate(headers) if "milking_cow_num" in h),
    "avg_dim":        next(i for i,h in enumerate(headers) if "avg_days_in_milk" in h),
    # clima
    "max_temp":   next(i for i,h in enumerate(headers) if "maximum_temperature" in h and "Weather" in h),
    "min_temp":   next(i for i,h in enumerate(headers) if "minimum_temperature" in h and "Weather" in h),
    "avg_temp":   next(i for i,h in enumerate(headers) if "average_temperature" in h and "Weather" in h),
    "precip":     next(i for i,h in enumerate(headers) if "Weather.precipitation" in h),
    "radiation":  next(i for i,h in enumerate(headers) if "Weather.radiation" in h),
    # metano entérico (vacas en ordeño)
    "ch4_lac":    next(i for i,h in enumerate(headers) if "enteric_methane_emission_for_LAC_COW" in h),
    # DMI hato total
    "dmi_total":  next(i for i,h in enumerate(headers) if "ration_daily_feed_total_across_pens.dry_matter_intake_total" in h),
    # CO2 suelo field_1
    "co2_soil":   next(i for i,h in enumerate(headers) if "profile_carbon_emissions.field='field_1'" in h),
}

def safe_float(v):
    try:
        return float(v) if v.strip() else None
    except ValueError:
        return None

data = {k: [safe_float(r[idx]) for r in data_rows] for k, idx in COLS.items()}

# ── Agregar datos por semana (media 7 días) para gráficas más legibles ─────────
def weekly_avg(series):
    out = []
    for i in range(0, len(series), 7):
        chunk = [v for v in series[i:i+7] if v is not None]
        out.append(round(sum(chunk)/len(chunk), 3) if chunk else None)
    return out

w_days = list(range(0, len(data["sim_day"]), 7))
weekly = {k: weekly_avg(v) for k, v in data.items()}
weekly["sim_day"] = [data["sim_day"][i] for i in w_days if i < len(data["sim_day"])]

# ── Serializar ────────────────────────────────────────────────────────────────
json_data = json.dumps({"daily": data, "weekly": weekly}, separators=(",", ":"))
n_days = len(data["sim_day"])
n_years = max(v for v in data["year"] if v is not None)

# ── HTML ──────────────────────────────────────────────────────────────────────
html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RuFaS Visualizer — {n_days} días / {int(n_years)} años</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:'Segoe UI',system-ui,sans-serif;background:#0f1117;color:#e2e8f0;min-height:100vh}}
  header{{background:#1a1f2e;border-bottom:1px solid #2d3748;padding:16px 24px;display:flex;align-items:center;gap:16px}}
  header h1{{font-size:1.3rem;font-weight:700;color:#63b3ed}}
  header span{{font-size:.85rem;color:#718096;background:#2d3748;padding:3px 10px;border-radius:12px}}
  nav{{display:flex;gap:0;background:#1a1f2e;border-bottom:1px solid #2d3748;padding:0 24px}}
  nav button{{background:none;border:none;color:#718096;padding:12px 20px;cursor:pointer;font-size:.9rem;border-bottom:3px solid transparent;transition:all .2s}}
  nav button.active{{color:#63b3ed;border-bottom-color:#63b3ed;font-weight:600}}
  nav button:hover{{color:#a0aec0}}
  .tab{{display:none;padding:24px;animation:fade .3s}}
  .tab.active{{display:block}}
  @keyframes fade{{from{{opacity:0;transform:translateY(4px)}}to{{opacity:1;transform:none}}}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:20px}}
  .card{{background:#1a1f2e;border:1px solid #2d3748;border-radius:12px;padding:20px}}
  .card h3{{font-size:.9rem;color:#a0aec0;margin-bottom:16px;text-transform:uppercase;letter-spacing:.05em}}
  .chart-wrap{{position:relative;height:240px}}
  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:20px}}
  .stat{{background:#1a1f2e;border:1px solid #2d3748;border-radius:10px;padding:14px 16px}}
  .stat-label{{font-size:.75rem;color:#718096;margin-bottom:4px}}
  .stat-value{{font-size:1.5rem;font-weight:700;color:#63b3ed}}
  .stat-unit{{font-size:.75rem;color:#4a5568;margin-left:4px}}
  .toggle{{display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap}}
  .toggle button{{font-size:.75rem;padding:4px 12px;border-radius:6px;border:1px solid #2d3748;background:#2d3748;color:#a0aec0;cursor:pointer;transition:all .15s}}
  .toggle button.on{{background:#2b4c7e;border-color:#63b3ed;color:#bee3f8}}
</style>
</head>
<body>

<header>
  <h1>🐄 RuFaS Visualizer</h1>
  <span>{n_days} días simulados</span>
  <span>{int(n_years)} años</span>
  <span id="res_label">Vista semanal</span>
</header>

<nav>
  <button class="active" onclick="showTab('pop')">Población</button>
  <button onclick="showTab('milk')">Producción Láctea</button>
  <button onclick="showTab('clima')">Clima</button>
  <button onclick="showTab('env')">Medioambiente</button>
</nav>

<div id="tab_pop" class="tab active">
  <div class="stats" id="stats_pop"></div>
  <div class="grid">
    <div class="card"><h3>Composición del hato</h3><div class="chart-wrap"><canvas id="c_herd"></canvas></div></div>
    <div class="card"><h3>Vacas lactantes vs secas</h3><div class="chart-wrap"><canvas id="c_cowtype"></canvas></div></div>
    <div class="card"><h3>Vacas totales en el tiempo</h3><div class="chart-wrap"><canvas id="c_cows_ts"></canvas></div></div>
    <div class="card"><h3>Días en leche (media del hato)</h3><div class="chart-wrap"><canvas id="c_dim"></canvas></div></div>
  </div>
</div>

<div id="tab_milk" class="tab">
  <div class="stats" id="stats_milk"></div>
  <div class="grid">
    <div class="card"><h3>Producción diaria de leche (kg/día)</h3><div class="chart-wrap"><canvas id="c_milk"></canvas></div></div>
    <div class="card"><h3>Consumo materia seca — hato total (kg)</h3><div class="chart-wrap"><canvas id="c_dmi"></canvas></div></div>
    <div class="card"><h3>Proteína en leche (kg/día)</h3><div class="chart-wrap"><canvas id="c_protein"></canvas></div></div>
    <div class="card"><h3>% Grasa en leche</h3><div class="chart-wrap"><canvas id="c_fat_pct"></canvas></div></div>
  </div>
</div>

<div id="tab_clima" class="tab">
  <div class="stats" id="stats_clima"></div>
  <div class="grid">
    <div class="card"><h3>Temperatura (°C)</h3><div class="chart-wrap"><canvas id="c_temp"></canvas></div></div>
    <div class="card"><h3>Precipitación acumulada semanal (mm)</h3><div class="chart-wrap"><canvas id="c_precip"></canvas></div></div>
    <div class="card"><h3>Radiación solar (MJ/m²)</h3><div class="chart-wrap"><canvas id="c_rad"></canvas></div></div>
  </div>
</div>

<div id="tab_env" class="tab">
  <div class="stats" id="stats_env"></div>
  <div class="grid">
    <div class="card"><h3>Metano entérico — vacas ordeño (g/día)</h3><div class="chart-wrap"><canvas id="c_ch4"></canvas></div></div>
    <div class="card"><h3>Emisiones CO₂ suelo field_1 (kg/ha)</h3><div class="chart-wrap"><canvas id="c_co2"></canvas></div></div>
    <div class="card"><h3>CH₄ vs nº vacas lactantes</h3><div class="chart-wrap"><canvas id="c_ch4_vs_lac"></canvas></div></div>
  </div>
</div>

<script>
const RAW = {json_data};

// ── helpers ──────────────────────────────────────────────────────────────────
function avg(arr){{const v=arr.filter(x=>x!=null);return v.length?v.reduce((a,b)=>a+b,0)/v.length:0}}
function mx(arr){{return Math.max(...arr.filter(x=>x!=null))}}
function mn(arr){{return Math.min(...arr.filter(x=>x!=null))}}
function fmt(n,dec=1){{return n==null?'—':n.toFixed(dec)}}
function last(arr){{return arr.filter(x=>x!=null).at(-1)}}

const D = RAW.weekly;  // default weekly

// ── tab switching ──────────────────────────────────────────────────────────
function showTab(id){{
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('nav button').forEach(b=>b.classList.remove('active'));
  document.getElementById('tab_'+id).classList.add('active');
  event.target.classList.add('active');
}}

// ── stat cards ──────────────────────────────────────────────────────────────
function statCard(label, value, unit, color='#63b3ed'){{
  return `<div class="stat">
    <div class="stat-label">${{label}}</div>
    <div class="stat-value" style="color:${{color}}">${{value}}<span class="stat-unit">${{unit}}</span></div>
  </div>`;
}}

document.getElementById('stats_pop').innerHTML =
  statCard('Animales totales (último día)', fmt(last(D.n_total),0), 'animales') +
  statCard('Vacas totales', fmt(last(D.n_cows_total),0), 'vacas', '#68d391') +
  statCard('Vacas lactantes', fmt(last(D.n_lactating),0), 'vacas', '#f6ad55') +
  statCard('Vacas secas', fmt(last(D.n_dry),0), 'vacas', '#fc8181');

document.getElementById('stats_milk').innerHTML =
  statCard('Leche máxima diaria', fmt(mx(D.milk_kg),0), 'kg/día') +
  statCard('Leche media', fmt(avg(D.milk_kg),0), 'kg/día', '#68d391') +
  statCard('DMI total medio', fmt(avg(D.dmi_total),0), 'kg MS/día', '#f6ad55') +
  statCard('Eficiencia láctea media', fmt(avg(D.milk_kg.map((v,i)=>D.dmi_total[i]?v/D.dmi_total[i]:null).filter(x=>x)),2), 'kg leche/kg MS', '#fc8181');

document.getElementById('stats_clima').innerHTML =
  statCard('Temp. media histórica', fmt(avg(D.avg_temp),1), '°C') +
  statCard('Temp. máxima', fmt(mx(D.max_temp),1), '°C', '#fc8181') +
  statCard('Temp. mínima', fmt(mn(D.min_temp),1), '°C', '#63b3ed') +
  statCard('Radiación media', fmt(avg(D.radiation),1), 'MJ/m²', '#f6ad55');

document.getElementById('stats_env').innerHTML =
  statCard('CH₄ máx. diario (vacas ordeño)', fmt(mx(D.ch4_lac)/1000,1), 'kg/día') +
  statCard('CH₄ medio', fmt(avg(D.ch4_lac)/1000,1), 'kg/día', '#68d391') +
  statCard('CO₂ suelo máx.', fmt(mx(D.co2_soil),1), 'kg/ha', '#f6ad55') +
  statCard('CO₂ suelo medio', fmt(avg(D.co2_soil),1), 'kg/ha', '#fc8181');

// ── Chart defaults ──────────────────────────────────────────────────────────
Chart.defaults.color = '#718096';
Chart.defaults.borderColor = '#2d3748';

const xDays = D.sim_day;
const xLabels = xDays.map(d=>{{
  if(d==null) return '';
  const yr = Math.floor(d/365)+1;
  const dy = Math.round(d%365)+1;
  return `A${{yr}} D${{dy}}`;
}});

function mkLine(id, datasets, yLabel=''){{
  return new Chart(document.getElementById(id),{{
    type:'line',
    data:{{labels:xLabels, datasets}},
    options:{{
      responsive:true, maintainAspectRatio:false,
      animation:{{duration:400}},
      plugins:{{legend:{{position:'top',labels:{{boxWidth:12,font:{{size:11}}}}}}}},
      scales:{{
        x:{{ticks:{{maxTicksLimit:8,font:{{size:10}}}},grid:{{color:'#1e2533'}}}},
        y:{{title:{{display:!!yLabel,text:yLabel,font:{{size:10}}}},grid:{{color:'#1e2533'}}}}
      }}
    }}
  }});
}}

// ── Gráficas Población ──────────────────────────────────────────────────────
mkLine('c_cowtype',[
  {{label:'Lactantes',data:D.n_lactating,borderColor:'#f6ad55',backgroundColor:'rgba(246,173,85,.15)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
  {{label:'Secas',data:D.n_dry,borderColor:'#fc8181',backgroundColor:'rgba(252,129,129,.1)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

mkLine('c_cows_ts',[
  {{label:'Vacas totales',data:D.n_cows_total,borderColor:'#63b3ed',backgroundColor:'rgba(99,179,237,.1)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
  {{label:'Animales totales',data:D.n_total,borderColor:'#68d391',backgroundColor:'rgba(104,211,145,.08)',fill:false,tension:.3,pointRadius:0,borderWidth:1.5,borderDash:[4,3]}},
]);

mkLine('c_dim',[
  {{label:'DIM media',data:D.avg_dim,borderColor:'#b794f4',backgroundColor:'rgba(183,148,244,.1)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

// Composición hato — doughnut última semana
(function(){{
  const lv = (arr)=>arr.filter(x=>x!=null).at(-1)||0;
  new Chart(document.getElementById('c_herd'),{{
    type:'doughnut',
    data:{{
      labels:['Lactantes','Secas','Novillas III','Novillas I+II','Terneras'],
      datasets:[{{
        data:[lv(D.n_lactating),lv(D.n_dry),lv(D.n_heifers)||0,0,lv(D.n_calves)],
        backgroundColor:['#f6ad55','#fc8181','#68d391','#63b3ed','#b794f4'],
        borderColor:'#0f1117',borderWidth:3,hoverOffset:8
      }}]
    }},
    options:{{
      responsive:true,maintainAspectRatio:false,
      plugins:{{legend:{{position:'right',labels:{{boxWidth:12,font:{{size:11}}}}}}}}
    }}
  }});
}})();

// ── Gráficas Leche ──────────────────────────────────────────────────────────
mkLine('c_milk',[
  {{label:'Leche (kg/día)',data:D.milk_kg,borderColor:'#63b3ed',backgroundColor:'rgba(99,179,237,.15)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

mkLine('c_dmi',[
  {{label:'DMI total (kg MS)',data:D.dmi_total,borderColor:'#f6ad55',backgroundColor:'rgba(246,173,85,.12)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

mkLine('c_protein',[
  {{label:'Proteína leche (kg/día)',data:D.milk_protein_kg,borderColor:'#68d391',backgroundColor:'rgba(104,211,145,.12)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

mkLine('c_fat_pct',[
  {{label:'% Grasa',data:D.milk_fat_pct,borderColor:'#fc8181',backgroundColor:'rgba(252,129,129,.1)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
],'%');

// ── Gráficas Clima ──────────────────────────────────────────────────────────
mkLine('c_temp',[
  {{label:'Máx.',data:D.max_temp,borderColor:'#fc8181',backgroundColor:'rgba(252,129,129,.08)',fill:false,tension:.3,pointRadius:0,borderWidth:1.5}},
  {{label:'Media',data:D.avg_temp,borderColor:'#f6ad55',backgroundColor:'rgba(246,173,85,.12)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
  {{label:'Mín.',data:D.min_temp,borderColor:'#63b3ed',backgroundColor:'rgba(99,179,237,.06)',fill:false,tension:.3,pointRadius:0,borderWidth:1.5}},
],'°C');

// Precipitación acumulada semanal
(function(){{
  const weekly_sum = [];
  const daily = RAW.daily.precip;
  for(let i=0;i<daily.length;i+=7){{
    const chunk = daily.slice(i,i+7).filter(x=>x!=null);
    weekly_sum.push(chunk.reduce((a,b)=>a+b,0));
  }}
  new Chart(document.getElementById('c_precip'),{{
    type:'bar',
    data:{{labels:xLabels,datasets:[{{
      label:'Precipitación (mm)',data:weekly_sum,
      backgroundColor:'rgba(99,179,237,.6)',borderColor:'#63b3ed',borderWidth:1
    }}]}},
    options:{{
      responsive:true,maintainAspectRatio:false,
      animation:{{duration:400}},
      plugins:{{legend:{{position:'top',labels:{{boxWidth:12,font:{{size:11}}}}}}}},
      scales:{{
        x:{{ticks:{{maxTicksLimit:8,font:{{size:10}}}},grid:{{color:'#1e2533'}}}},
        y:{{title:{{display:true,text:'mm/semana',font:{{size:10}}}},grid:{{color:'#1e2533'}}}}
      }}
    }}
  }});
}})();

mkLine('c_rad',[
  {{label:'Radiación (MJ/m²)',data:D.radiation,borderColor:'#f6ad55',backgroundColor:'rgba(246,173,85,.15)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

// ── Gráficas Medioambiente ──────────────────────────────────────────────────
mkLine('c_ch4',[
  {{label:'CH₄ entérico LAC (g/día)',data:D.ch4_lac,borderColor:'#48bb78',backgroundColor:'rgba(72,187,120,.12)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

mkLine('c_co2',[
  {{label:'CO₂ suelo field_1 (kg/ha)',data:D.co2_soil,borderColor:'#f6ad55',backgroundColor:'rgba(246,173,85,.12)',fill:true,tension:.3,pointRadius:0,borderWidth:2}},
]);

// CH4 vs lactantes — scatter
(function(){{
  const pts = D.ch4_lac.map((v,i)=>{{
    const x = D.n_lactating[i];
    return (v!=null && x!=null) ? {{x:Math.round(x), y:parseFloat((v/1000).toFixed(2))}} : null;
  }}).filter(p=>p!=null);
  new Chart(document.getElementById('c_ch4_vs_lac'),{{
    type:'scatter',
    data:{{datasets:[{{
      label:'CH₄ (kg) vs Lactantes',data:pts,
      backgroundColor:'rgba(104,211,145,.5)',borderColor:'#68d391',pointRadius:3
    }}]}},
    options:{{
      responsive:true,maintainAspectRatio:false,
      animation:{{duration:300}},
      plugins:{{legend:{{position:'top',labels:{{boxWidth:12,font:{{size:11}}}}}}}},
      scales:{{
        x:{{title:{{display:true,text:'Vacas lactantes',font:{{size:10}}}},grid:{{color:'#1e2533'}}}},
        y:{{title:{{display:true,text:'CH₄ (kg/día)',font:{{size:10}}}},grid:{{color:'#1e2533'}}}}
      }}
    }}
  }});
}})();
</script>
</body>
</html>"""

out = Path("rufas_viz.html")
out.write_text(html, encoding="utf-8")
print(f"✓ Generado: {out.resolve()}")
print(f"  Abre en el navegador: open {out.resolve()}")
