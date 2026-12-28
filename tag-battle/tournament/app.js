const $ = id => document.getElementById(id);
let state = null;
let running = false;
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number = value => value == null ? '—' : Number.isInteger(value) ? String(value) : value.toFixed(1);
const median = values => { const a = [...values].sort((a,b) => a-b); const n=a.length; return n ? (a[Math.floor((n-1)/2)]+a[Math.floor(n/2)])/2 : null; };
const names = id => state.participants.find(p => p.id === id).name;
function render() {
  const next = state.next;
  $('run').disabled = running || state.busy || state.pending.length > 0 || !next;
  $('run').textContent = running || state.busy ? '試合を実行中…' : '次の1試合を実行して観戦 ↗';
  $('next-title').textContent = state.pending.length ? '参加コードの登録待ち' : next ? `${names(next.chaser_id)} vs ${names(next.runner_id)}` : '全60試合が終了しました';
  $('next-detail').textContent = next ? `第${next.number}試合 / Seed ${next.seed} · 左がchaser、右がrunner` : '鬼・逃走者それぞれの最終順位が確定しました。';
  $('progress-label').textContent = `${state.matches.length} / ${state.schedule.length} 試合`;
  $('progress').value = state.matches.length;
  $('message').className = state.last_error ? 'error' : '';
  $('message').textContent = state.pending.length ? state.pending.join(' ・ ') : state.last_error || (running ? '終了すると観戦タブにリプレイが表示されます。' : '次のボタンを押すまで試合は始まりません。');
  const cfg = state.game;
  $('rules').textContent = `自分同士を除く6カード × 10シード（${state.seeds.join(', ')}）。各戦略は計20試合の終了ターン中央値で評価。鬼${cfg.num_chasers}体 / 逃走者${cfg.num_runners}体 / 上限${cfg.max_turns}ターン / 速度${cfg.max_speed} / 捕獲距離${cfg.capture_distance}。時間切れは上限ターンとして集計。AI例外のある試合は未集計で停止します。`;
  for (const role of ['chasers','runners']) {
    $(role).innerHTML = state[role].map(p => `<tr><td>${p.rank ?? '—'}</td><td>${escapeHTML(p.name)}</td><td><strong>${number(p.median)}</strong><small>${p.games === p.expected ? '確定' : '暫定'} / turns</small></td><td>${p.games}/${p.expected}</td></tr>`).join('');
  }
  $('matrix').innerHTML = '<thead><tr><th>鬼 ＼ 逃走者</th>' + state.participants.map(p => `<th>${escapeHTML(p.name)}</th>`).join('') + '</tr></thead><tbody>' + state.participants.map(c => '<tr><th>'+escapeHTML(c.name)+'</th>'+state.participants.map(r => {
    const rows = state.matches.filter(m=>m.chaser_id === c.id && m.runner_id === r.id);
    return c.id===r.id ? '<td>対象外</td>' : `<td><strong>${number(median(rows.map(m=>m.final_turn)))}</strong><small>${rows.length}/10 試合</small></td>`;
  }).join('')+'</tr>').join('')+'</tbody>';
  const open = new Set([...document.querySelectorAll('details[open]')].map(el=>el.dataset.seed));
  $('schedule').innerHTML = state.seeds.map(seed => {
    const games = state.schedule.filter(g=>g.seed === seed);
    const done = games.filter(g=>state.matches.some(m=>m.number===g.number)).length;
    return `<details class="seed-group" data-seed="${seed}" ${open.has(String(seed)) || next?.seed === seed ? 'open' : ''}><summary>Seed ${seed} <span class="role">— ${done}/6 試合</span></summary>` + games.map(g=>{
      const row = state.matches.find(m=>m.number===g.number);
      return `<div class="fixture ${next?.number===g.number ? 'next' : ''}"><span class="number">${String(g.number).padStart(2,'0')}</span><span><span class="role">C</span> ${escapeHTML(names(g.chaser_id))} <span class="role">vs R</span> ${escapeHTML(names(g.runner_id))}</span><span class="result">${row ? `${row.final_turn} turns · ${row.survivors}人生存` : next?.number===g.number ? '次の試合' : '未実行'}</span>${row ? `<a href="${row.replay_url}" target="_blank" rel="noopener">リプレイを観る ↗</a>` : '<span></span>'}</div>`;
    }).join('')+'</details>';
  }).join('');
}
async function refresh() {
  const response = await fetch('/api/status');
  if (!response.ok) throw new Error('大会情報を取得できません');
  state = await response.json(); render();
}
$('run').addEventListener('click', async () => {
  if (running || !state?.next) return;
  const game = state.next;
  // Open synchronously in the user gesture, before the long POST, to avoid popup blocking.
  const replay = window.open('about:blank', '_blank');
  if (replay) {
    replay.opener = null;
    replay.document.title = 'TAG BATTLE — 試合を実行中';
    replay.document.body.textContent = `第${game.number}試合 / Seed ${game.seed} を実行中です。このタブに観戦HTMLが表示されます。`;
  }
  running = true; render();
  let errorMessage = '';
  try {
    const response = await fetch('/api/run', {method:'POST', headers:{'Content-Type':'application/json','X-League-Token':state.token}, body:JSON.stringify({number:game.number})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    $('latest').innerHTML = `<a href="${result.replay_url}" target="_blank" rel="noopener">第${game.number}試合の観戦HTMLを開く ↗</a>`;
    if (replay && !replay.closed) replay.location.replace(result.replay_url);
  } catch (error) {
    errorMessage = error.message;
    if (replay && !replay.closed) replay.document.body.textContent = `試合を完了できませんでした。大会画面を確認してください。${error.message}`;
  } finally {
    running = false;
    try { await refresh(); } catch (error) { errorMessage ||= error.message; }
    if (errorMessage) { $('message').textContent = errorMessage; $('message').className = 'error'; }
  }
});
refresh().catch(error=> { $('message').textContent=error.message+'。python3 serve_tournament.py --view で起動してください。'; $('message').className='error'; });

// Refresh scores from other spectator tabs; GET never starts a match.
setInterval(() => { if (!running) refresh().catch(() => {}); }, 3000);
