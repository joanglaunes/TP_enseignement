# Ce fichier définit des fonctions pour l'affichage d'un diagramme animé d'une chaîne de Markov
# dans un notebook jupyter. Voir le notebook Chaines_de_Markov.ipynb pour un exemple d'utilisation.
# Ce code a été généré par l'IA Claude (Anthropic).


import numpy as np
from IPython import display

def diagram_svg(T, labels, uid):
    # renvoie le code SVG du diagramme (sans créer de fichier), avec des identifiants uniques
    # pour les états (uid_n0, uid_n1, ...) et les transitions (uid_e0_1, ...) afin de pouvoir les colorer en JavaScript
    import graphviz
    N = T.shape[0]
    dot = graphviz.Digraph()
    dot.attr(rankdir='LR')
    for i in range(N):
        dot.node(labels[i], id=f"{uid}_n{i}", style='filled', fillcolor='white')
    for i in range(N):
        for j in range(N):
            if T[i,j]>0:
                dot.edge(labels[i], labels[j], label=str(T[i,j]), id=f"{uid}_e{i}_{j}")
    svg = dot.pipe(format='svg').decode('utf-8')
    return svg[svg.find('<svg'):]

def animate_diagram(T, labels=None, traj=None, distribs=None, speed=2, autoplay=True):
    # affiche dans le notebook une animation du diagramme de la chaîne de Markov, sans créer de fichier.
    # - traj : trajectoire simulée (suite d'indices d'états X_0, X_1, ...) : l'état courant est rempli en rouge
    #          et la dernière transition effectuée est surlignée en rouge
    # - distribs : suite de lois (mu_0, mu_1, ...) : chaque état est rempli avec une intensité de rouge
    #          proportionnelle à sa probabilité
    # - speed : vitesse initiale, en itérations par seconde (réglable ensuite avec le curseur "vitesse")
    # Le diagramme est calculé une seule fois par graphviz ; l'animation est ensuite jouée par le navigateur,
    # ce qui permet de la contrôler (lecture/pause, pas à pas, vitesse, position) sans bloquer le noyau Python.
    import json, uuid
    N = T.shape[0]
    if labels is None:
        labels = [str(i+1) for i in range(N)]
    uid = "mk" + uuid.uuid4().hex[:10]
    svg = diagram_svg(T, labels, uid)
    if traj is not None:
        data = dict(mode="traj", N=N, labels=list(map(str, labels)), X=[int(x) for x in traj])
        n_frames = len(traj)
    else:
        P = np.real(np.asarray(distribs, dtype=complex)).reshape(-1, N)
        data = dict(mode="distrib", N=N, labels=list(map(str, labels)), P=np.round(P, 6).tolist())
        n_frames = P.shape[0]
    data["autoplay"] = bool(autoplay)
    html_code = f"""
<div id="{uid}" style="font-family: sans-serif; font-size: 13px; padding: 4px 0;">
  <div>{svg}</div>
  <div data-r="info" style="font-family: monospace; margin: 6px 0; min-height: 2.6em; white-space: pre-wrap;"></div>
  <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
    <button data-r="first" title="revenir à n = 0">&#9198;</button>
    <button data-r="prev" title="pas précédent">&minus;1</button>
    <button data-r="play" style="min-width: 6.5em;"></button>
    <button data-r="next" title="pas suivant">+1</button>
    <label style="margin-left: 8px;">n
      <input data-r="pos" type="range" min="0" max="{n_frames-1}" step="1" value="0" style="width: 220px; vertical-align: middle;">
    </label>
    <label style="margin-left: 8px;">vitesse
      <input data-r="speed" type="range" min="-1" max="2" step="0.01" value="{np.log10(speed):.3f}" style="width: 160px; vertical-align: middle;">
      <span data-r="speedval"></span>
    </label>
  </div>
</div>
<script>
(function() {{
  const uid = "{uid}";
  const sc = document.currentScript;
  const root = (sc && sc.previousElementSibling && sc.previousElementSibling.id === uid)
               ? sc.previousElementSibling : document.getElementById(uid);
  if (!root) return;
  const D = {json.dumps(data)};
  const el = (r) => root.querySelector('[data-r="' + r + '"]');
  const byId = (id) => root.querySelector('[id="' + id + '"]');
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const shapes = [];
  for (let i = 0; i < D.N; i++) {{
    const g = byId(uid + '_n' + i);
    shapes.push(g ? g.querySelector('ellipse, polygon, path') : null);
  }}
  const nF = (D.mode === 'traj') ? D.X.length : D.P.length;
  const info = el('info'), pos = el('pos'), btn = el('play'), speedIn = el('speed'), speedVal = el('speedval');
  let k = 0, playing = false, gen = 0, acc = 0, last = null, speed = 1, litEdge = null;

  function red(p) {{
    const v = Math.round(255 * (1 - Math.min(Math.max(p, 0), 1)));
    return 'rgb(255,' + v + ',' + v + ')';
  }}
  function lightEdge(i, j, on) {{
    const g = byId(uid + '_e' + i + '_' + j);
    if (!g) return;
    g.querySelectorAll('path, polygon').forEach(function(e) {{
      e.style.stroke = on ? 'red' : '';
      e.style.strokeWidth = on ? '2.5' : '';
      if (e.tagName.toLowerCase() === 'polygon') e.style.fill = on ? 'red' : '';
    }});
    g.querySelectorAll('text').forEach(function(t) {{ t.style.fill = on ? 'red' : ''; }});
  }}
  function render() {{
    for (let i = 0; i < D.N; i++) {{
      const p = (D.mode === 'traj') ? (D.X[k] === i ? 1 : 0) : D.P[k][i];
      if (shapes[i]) shapes[i].style.fill = red(p);
    }}
    if (litEdge) {{ lightEdge(litEdge[0], litEdge[1], false); litEdge = null; }}
    if (D.mode === 'traj') {{
      if (k > 0) {{ litEdge = [D.X[k-1], D.X[k]]; lightEdge(litEdge[0], litEdge[1], true); }}
      const start = Math.max(0, k - 25);
      let s = (start > 0 ? '…, ' : '');
      for (let m = start; m < k; m++) s += esc(D.labels[D.X[m]]) + ', ';
      s += '<b style="color: red;">' + esc(D.labels[D.X[k]]) + '</b>';
      info.innerHTML = 'n = ' + k + ' / ' + (nF - 1) + '     X_n = <b>' + esc(D.labels[D.X[k]]) + '</b>\\n' + s;
    }} else {{
      const parts = D.P[k].map(function(p, i) {{ return esc(D.labels[i]) + ': ' + p.toFixed(4); }});
      info.innerHTML = 'n = ' + k + ' / ' + (nF - 1) + '     loi de X_n : (' + parts.join(', ') + ')';
    }}
    pos.value = k;
  }}
  function loop(my, t) {{
    if (!playing || my !== gen) return;
    if (last === null) last = t;
    acc += (t - last) / 1000 * speed;
    last = t;
    const steps = Math.floor(acc);
    if (steps > 0) {{
      acc -= steps;
      k = Math.min(k + steps, nF - 1);
      render();
      if (k >= nF - 1) {{ setPlaying(false); return; }}
    }}
    requestAnimationFrame(function(t2) {{ loop(my, t2); }});
  }}
  function setPlaying(b) {{
    playing = b;
    gen++;
    btn.innerHTML = b ? '&#9208; Pause' : '&#9654; Lecture';
    if (b) {{
      if (k >= nF - 1) {{ k = 0; render(); }}
      acc = 0; last = null;
      const my = gen;
      requestAnimationFrame(function(t) {{ loop(my, t); }});
    }}
  }}
  function setSpeed() {{
    speed = Math.pow(10, parseFloat(speedIn.value));
    speedVal.textContent = (speed < 10 ? speed.toFixed(2) : speed.toFixed(0)) + ' it/s';
  }}
  btn.addEventListener('click', function() {{ setPlaying(!playing); }});
  el('first').addEventListener('click', function() {{ setPlaying(false); k = 0; render(); }});
  el('prev').addEventListener('click', function() {{ setPlaying(false); k = Math.max(k - 1, 0); render(); }});
  el('next').addEventListener('click', function() {{ setPlaying(false); k = Math.min(k + 1, nF - 1); render(); }});
  pos.addEventListener('input', function() {{ k = parseInt(pos.value); acc = 0; render(); }});
  speedIn.addEventListener('input', setSpeed);
  setSpeed();
  render();
  setPlaying(D.autoplay && nF > 1);
}})();
</script>
"""
    display.display(display.HTML(html_code))

def animate_markov(T, labels=None, init_distrib=None, speed=2, autoplay=True):
    # anime le diagramme de la chaîne de Markov de matrice T simulée en continu, sans limite sur le nombre d'itérations.
    # La simulation est faite directement par le navigateur (en JavaScript), au rythme de l'animation.
    # - speed : vitesse initiale en itérations par seconde, réglable ensuite avec le curseur (de 0.1 à 10 millions)
    # - option "moyenne entre deux images" (cochée par défaut) : l'écran n'affiche qu'environ 60 images par seconde,
    #   donc à grande vitesse chaque image regroupe de nombreuses itérations ; chaque état est alors rempli avec une
    #   intensité de rouge égale à la proportion de ces itérations passées dans cet état (ce que ferait l'œil avec
    #   un écran infiniment rapide). Décochée, seul l'état courant au moment de l'image est affiché.
    # Sont aussi affichées les fréquences de visite de chaque état depuis le début.
    import json, uuid
    N = T.shape[0]
    if labels is None:
        labels = [str(i+1) for i in range(N)]
    if init_distrib is None:
        init_distrib = np.ones(N)/N
    init = np.asarray(init_distrib, dtype=float).reshape(N)
    uid = "mk" + uuid.uuid4().hex[:10]
    svg = diagram_svg(T, labels, uid)
    C = np.cumsum(T / T.sum(axis=1, keepdims=True), axis=1)    # fonctions de répartition des lignes de T
    C0 = np.cumsum(init / init.sum())                          # fonction de répartition de la loi initiale
    data = dict(N=N, labels=list(map(str, labels)), C=C.ravel().tolist(), C0=C0.tolist(), autoplay=bool(autoplay))
    html_code = f"""
<div id="{uid}" style="font-family: sans-serif; font-size: 13px; padding: 4px 0;">
  <div>{svg}</div>
  <div data-r="info" style="font-family: monospace; margin: 6px 0; min-height: 3.9em; white-space: pre-wrap;"></div>
  <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">
    <button data-r="play" style="min-width: 6.5em;"></button>
    <button data-r="next" title="une itération">+1</button>
    <button data-r="reset" title="recommencer avec un nouvel état initial">&#8634; Recommencer</button>
    <label style="margin-left: 8px;" title="chaque image montre la proportion des itérations passées dans chaque état depuis l'image précédente ; décoché : seul l'état courant est affiché">
      <input data-r="avg" type="checkbox" checked style="vertical-align: middle;"> moyenne entre deux images
    </label>
    <label style="margin-left: 8px;">vitesse
      <input data-r="speed" type="range" min="-1" max="7" step="0.01" value="{np.log10(speed):.3f}" style="width: 280px; vertical-align: middle;">
      <span data-r="speedval" style="display: inline-block; min-width: 8em;"></span>
    </label>
  </div>
</div>
<script>
(function() {{
  const uid = "{uid}";
  const sc = document.currentScript;
  const root = (sc && sc.previousElementSibling && sc.previousElementSibling.id === uid)
               ? sc.previousElementSibling : document.getElementById(uid);
  if (!root) return;
  const D = {json.dumps(data)};
  const N = D.N, C = Float64Array.from(D.C), C0 = Float64Array.from(D.C0);
  const el = (r) => root.querySelector('[data-r="' + r + '"]');
  const byId = (id) => root.querySelector('[id="' + id + '"]');
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const shapes = [];
  for (let i = 0; i < N; i++) {{
    const g = byId(uid + '_n' + i);
    shapes.push(g ? g.querySelector('ellipse, polygon, path') : null);
  }}
  const info = el('info'), btn = el('play'), speedIn = el('speed'), speedVal = el('speedval'), avgBox = el('avg');
  const RING = 32, ring = new Int32Array(RING);         // derniers états visités
  const counts = new Float64Array(N), fc = new Float64Array(N);   // visites depuis le début / depuis la dernière image
  let x = 0, prev = -1, n = 0, playing = false, gen = 0, acc = 0, last = null, speed = 1, litEdge = null;
  let rateSteps = 0, rateTime = 0, realRate = null;

  function red(p) {{
    const v = Math.round(255 * (1 - Math.min(Math.max(p, 0), 1)));
    return 'rgb(255,' + v + ',' + v + ')';
  }}
  function lightEdge(i, j, on) {{
    const g = byId(uid + '_e' + i + '_' + j);
    if (!g) return;
    g.querySelectorAll('path, polygon').forEach(function(e) {{
      e.style.stroke = on ? 'red' : '';
      e.style.strokeWidth = on ? '2.5' : '';
      if (e.tagName.toLowerCase() === 'polygon') e.style.fill = on ? 'red' : '';
    }});
    g.querySelectorAll('text').forEach(function(t) {{ t.style.fill = on ? 'red' : ''; }});
  }}
  function sample(cum, base) {{
    const u = Math.random();
    let j = 0;
    while (j < N - 1 && u >= cum[base + j]) j++;
    return j;
  }}
  function advance(steps) {{
    // simule 'steps' itérations de la chaîne
    let xx = x, pp = prev;
    for (let s = 0; s < steps; s++) {{
      pp = xx;
      const base = xx * N, u = Math.random();
      let j = 0;
      while (j < N - 1 && u >= C[base + j]) j++;
      xx = j;
      fc[j] += 1;
      n += 1;
      ring[n & (RING - 1)] = j;
    }}
    x = xx; prev = pp;
  }}
  function fmt(s) {{
    if (s < 100) return s.toPrecision(2);
    const p = Math.pow(10, Math.floor(Math.log10(s)) - 2);
    return (Math.round(s / p) * p).toLocaleString('fr-FR');
  }}
  function showSpeed() {{
    let s = fmt(speed) + ' it/s';
    if (playing && speed > 1000 && realRate !== null && realRate < 0.8 * speed) s += ' (atteint : ' + fmt(realRate) + ')';
    speedVal.textContent = s;
  }}
  function draw(done, manual) {{
    // done : nombre d'itérations depuis la dernière image
    for (let i = 0; i < N; i++) {{
      const p = avgBox.checked ? fc[i] / done : (i === x ? 1 : 0);
      if (shapes[i]) shapes[i].style.fill = red(p);
    }}
    if (litEdge) {{ lightEdge(litEdge[0], litEdge[1], false); litEdge = null; }}
    const slow = manual || (done === 1 && speed < 40);
    if (slow && prev >= 0) {{ litEdge = [prev, x]; lightEdge(prev, x, true); }}
    let s = 'n = ' + n.toLocaleString('fr-FR') + '     X_n = <b>' + esc(D.labels[x]) + '</b>\\n';
    if (manual || speed < 40) {{
      const start = Math.max(0, n - 25);
      s += (start > 0 ? '…, ' : '');
      for (let m = start; m < n; m++) s += esc(D.labels[ring[m & (RING - 1)]]) + ', ';
      s += '<b style="color: red;">' + esc(D.labels[x]) + '</b>';
    }}
    const freqs = Array.from(counts, function(c, i) {{ return esc(D.labels[i]) + ': ' + (c / (n + 1)).toFixed(4); }});
    s += '\\nfréquences de visite : (' + freqs.join(', ') + ')';
    info.innerHTML = s;
  }}
  function reset() {{
    x = sample(C0, 0); prev = -1; n = 0;
    counts.fill(0); counts[x] = 1;
    ring[0] = x;
    fc.fill(0); fc[x] = 1;
    draw(1, true);
  }}
  function loop(my, t) {{
    if (!playing || my !== gen) return;
    if (last === null) last = t;
    const dt = Math.min((t - last) / 1000, 0.1);
    last = t;
    acc += dt * speed;
    const want = Math.floor(acc);
    acc -= want;
    fc.fill(0);
    let done = 0;
    const t0 = performance.now();
    while (done < want) {{
      const chunk = Math.min(want - done, 50000);
      advance(chunk);
      done += chunk;
      if (performance.now() - t0 > 10) {{ acc = 0; break; }}   // le navigateur ne suit pas : on abandonne le retard
    }}
    rateSteps += done; rateTime += dt;
    if (rateTime > 0.5) {{ realRate = rateSteps / rateTime; rateSteps = 0; rateTime = 0; showSpeed(); }}
    if (done > 0) {{
      for (let i = 0; i < N; i++) counts[i] += fc[i];
      draw(done, false);
    }}
    requestAnimationFrame(function(t2) {{ loop(my, t2); }});
  }}
  function setPlaying(b) {{
    playing = b;
    gen++;
    btn.innerHTML = b ? '&#9208; Pause' : '&#9654; Lecture';
    realRate = null; rateSteps = 0; rateTime = 0;
    showSpeed();
    if (b) {{
      acc = 0; last = null;
      const my = gen;
      requestAnimationFrame(function(t) {{ loop(my, t); }});
    }}
  }}
  btn.addEventListener('click', function() {{ setPlaying(!playing); }});
  el('next').addEventListener('click', function() {{
    setPlaying(false); fc.fill(0); advance(1); for (let i = 0; i < N; i++) counts[i] += fc[i]; draw(1, true);
  }});
  el('reset').addEventListener('click', reset);
  speedIn.addEventListener('input', function() {{
    speed = Math.pow(10, parseFloat(speedIn.value)); realRate = null; rateSteps = 0; rateTime = 0; showSpeed();
  }});
  avgBox.addEventListener('change', function() {{ if (!playing) {{ fc.fill(0); fc[x] = 1; draw(1, true); }} }});
  speed = Math.pow(10, parseFloat(speedIn.value));
  reset();
  setPlaying(D.autoplay);
}})();
</script>
"""
    display.display(display.HTML(html_code))
