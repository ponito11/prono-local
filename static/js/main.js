function renderPrediction(data){
  const markets = data.markets;
  const odds = data.odds;

  const rows = Object.keys(markets).map(k => `
    <div class="row">
      <div class="k">${k}</div>
      <div class="p">${markets[k]}%</div>
      <div class="o">${odds[k]}</div>
    </div>
  `).join("");

  return `
    <div class="pred">
      <div class="best">
        🔥 BEST BET : <b>${data.best_bet}</b>
        <span class="pill">Cote ${data.best_odds}</span>
        <span class="pill">Confiance ${data.best_confidence}%</span>
      </div>

      <div class="meta">
        xG: ${data.xg_home} - ${data.xg_away}
        • Score probable: ${data.most_likely_score}
        • ${data.status === "LIVE" ? ("Live: " + data.minute + "' (" + data.score + ")") : "À venir"}
      </div>

      <div class="table">
        <div class="row head">
          <div class="k">Marché</div><div class="p">Proba</div><div class="o">Cote</div>
        </div>
        ${rows}
      </div>
    </div>
  `;
}

function predictMatch(id){
  const box = document.getElementById("result-" + id);
  box.innerHTML = `<div class="loading">Analyse…</div>`;

  fetch("/predict/" + id)
    .then(r => r.json())
    .then(data => {
      if (data.error){
        box.innerHTML = `<div class="error">${data.error}</div>`;
        return;
      }
      box.innerHTML = renderPrediction(data);
    })
    .catch(() => {
      box.innerHTML = `<div class="error">Erreur serveur</div>`;
    });
}

function hardRefresh(){
  fetch("/refresh").then(() => location.reload());
}
