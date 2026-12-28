/**
 * Tag Battle - Web Replay Visualizer Logic
 */

class TagBattleVisualizer {
  constructor() {
    this.canvas = document.getElementById('game-canvas');
    this.ctx = this.canvas.getContext('2d');

    // Match data
    this.matchData = null;
    this.frames = [];
    this.currentFrameIdx = 0;

    // Playback state
    this.isPlaying = false;
    this.playbackSpeed = 1.0;
    this.isLooping = true;
    this.lastTimestamp = 0;
    this.frameAccumulator = 0;

    // View options
    this.showTrails = true;
    this.showLabels = true;
    this.showCaptureRing = false;

    // Capture particle animations
    this.activeParticles = [];

    this.initElements();
    this.initEventListeners();
    this.resizeCanvas();
    this.checkUrlParams();

    // Start render loop
    requestAnimationFrame((ts) => this.renderLoop(ts));
  }

  initElements() {
    this.btnPlay = document.getElementById('btn-play');
    this.btnPrev = document.getElementById('btn-prev');
    this.btnNext = document.getElementById('btn-next');
    this.btnStart = document.getElementById('btn-start');
    this.btnEnd = document.getElementById('btn-end');
    this.btnScreenshot = document.getElementById('btn-screenshot');

    this.slider = document.getElementById('timeline-slider');
    this.speedSelect = document.getElementById('speed-select');
    this.fileInput = document.getElementById('json-file-input');
    this.dropOverlay = document.getElementById('drop-overlay');

    this.toggleTrails = document.getElementById('toggle-trails');
    this.toggleLabels = document.getElementById('toggle-labels');
    this.toggleRadius = document.getElementById('toggle-radius');
    this.toggleLoop = document.getElementById('toggle-loop');

    this.currentTurnLabel = document.getElementById('current-turn-label');
    this.maxTurnLabel = document.getElementById('max-turn-label');
    this.turnPercentLabel = document.getElementById('turn-percent-label');

    this.runnersAliveCount = document.getElementById('runners-alive-count');
    this.runnersProgressBar = document.getElementById('runners-progress-bar');
    this.metricScore = document.getElementById('metric-score');
    this.metricSpeed = document.getElementById('metric-speed');
    this.metricCapDist = document.getElementById('metric-cap-dist');
    this.metricOutcome = document.getElementById('metric-outcome');
    this.leaderboardList = document.getElementById('chaser-leaderboard');
    this.eventsList = document.getElementById('capture-events-list');
  }

  initEventListeners() {
    window.addEventListener('resize', () => this.resizeCanvas());

    // Controls
    this.btnPlay.addEventListener('click', () => this.togglePlay());
    this.btnPrev.addEventListener('click', () => this.stepFrame(-1));
    this.btnNext.addEventListener('click', () => this.stepFrame(1));
    this.btnStart.addEventListener('click', () => this.seekTo(0));
    this.btnEnd.addEventListener('click', () => this.seekTo(this.frames.length - 1));

    this.slider.addEventListener('input', (e) => {
      this.seekTo(parseInt(e.target.value, 10));
    });

    this.speedSelect.addEventListener('change', (e) => {
      this.playbackSpeed = parseFloat(e.target.value);
    });

    this.toggleTrails.addEventListener('change', (e) => {
      this.showTrails = e.target.checked;
    });
    this.toggleLabels.addEventListener('change', (e) => {
      this.showLabels = e.target.checked;
    });
    this.toggleRadius.addEventListener('change', (e) => {
      this.showCaptureRing = e.target.checked;
    });
    this.toggleLoop.addEventListener('change', (e) => {
      this.isLooping = e.target.checked;
    });

    this.btnScreenshot.addEventListener('click', () => this.takeSnapshot());

    // File input
    this.fileInput.addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (file) this.loadFile(file);
    });

    // Drag and Drop
    window.addEventListener('dragover', (e) => {
      e.preventDefault();
      this.dropOverlay.classList.add('active');
    });
    window.addEventListener('dragleave', (e) => {
      if (e.relatedTarget === null) {
        this.dropOverlay.classList.remove('active');
      }
    });
    window.addEventListener('drop', (e) => {
      e.preventDefault();
      this.dropOverlay.classList.remove('active');
      const file = e.dataTransfer.files[0];
      if (file && file.name.endsWith('.json')) {
        this.loadFile(file);
      }
    });

    // Keyboard navigation
    window.addEventListener('keydown', (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;

      if (e.code === 'Space') {
        e.preventDefault();
        this.togglePlay();
      } else if (e.code === 'ArrowLeft') {
        e.preventDefault();
        this.stepFrame(-1);
      } else if (e.code === 'ArrowRight') {
        e.preventDefault();
        this.stepFrame(1);
      } else if (e.code === 'Home') {
        e.preventDefault();
        this.seekTo(0);
      } else if (e.code === 'End') {
        e.preventDefault();
        this.seekTo(this.frames.length - 1);
      }
    });
  }

  resizeCanvas() {
    const rect = this.canvas.parentElement.getBoundingClientRect();
    const size = Math.floor(Math.min(rect.width, rect.height > 0 ? rect.height : rect.width));
    const dpr = window.devicePixelRatio || 1;

    this.canvas.width = Math.round(size * dpr);
    this.canvas.height = Math.round(size * dpr);
    this.canvas.style.width = `${size}px`;
    this.canvas.style.height = `${size}px`;

    this.canvasSize = size;
    this.dpr = dpr;

    // Reset transform matrix and apply exact DPR scaling
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  async checkUrlParams() {
    const embedded = document.getElementById('embedded-match-data');
    if (embedded) {
      try {
        this.loadMatchData(JSON.parse(embedded.textContent));
        this.play();
        return;
      } catch (err) {
        console.warn('Could not load embedded match data:', err);
      }
    }

    const params = new URLSearchParams(window.location.search);
    const logUrl = params.get('log');
    if (logUrl) {
      try {
        const response = await fetch(logUrl);
        if (response.ok) {
          const data = await response.json();
          this.loadMatchData(data);
          this.play();
        }
      } catch (err) {
        console.warn('Could not auto-load log from URL:', err);
      }
    }
  }

  loadFile(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result);
        this.loadMatchData(data);
        this.play();
      } catch (err) {
        alert('Invalid JSON match file: ' + err.message);
      }
    };
    reader.readAsText(file);
  }

  loadMatchData(data) {
    this.matchData = data;
    this.frames = data.frames || [];
    this.currentFrameIdx = 0;
    this.slider.max = Math.max(0, this.frames.length - 1);
    this.slider.value = 0;

    this.activeParticles = [];

    this.updateSidebarStats();
    this.buildLeaderboard();
    this.buildTimelineEvents();
    this.updateUI();
  }

  updateSidebarStats() {
    if (!this.matchData) return;
    const config = this.matchData.config || {};
    const maxTurns = config.max_turns || 10000;
    const score = this.matchData.score || 0;
    const surviving = this.matchData.surviving_runners || 0;

    this.maxTurnLabel.textContent = maxTurns;
    this.metricScore.textContent = `${score} turns`;
    this.metricSpeed.textContent = (config.max_speed || 0.02).toFixed(3);
    this.metricCapDist.textContent = (config.capture_distance || 0.02).toFixed(3);

    if (surviving === 0) {
      this.metricOutcome.textContent = 'Chaser Win';
      this.metricOutcome.className = 'metric-value outcome-badge chaser-win';
    } else {
      this.metricOutcome.textContent = 'Runner Survived';
      this.metricOutcome.className = 'metric-value outcome-badge runner-win';
    }
  }

  buildLeaderboard() {
    this.leaderboardList.innerHTML = '';
    const captureEvents = this.matchData.capture_events || [];
    const killsByChaser = {};

    const numChasers = this.matchData.config?.num_chasers || 5;
    for (let i = 0; i < numChasers; i++) killsByChaser[i] = 0;

    captureEvents.forEach((ev) => {
      killsByChaser[ev.chaser_id] = (killsByChaser[ev.chaser_id] || 0) + 1;
    });

    const sortedChasers = Object.entries(killsByChaser).sort((a, b) => b[1] - a[1]);

    sortedChasers.forEach(([cid, kills]) => {
      const item = document.createElement('div');
      item.className = 'leaderboard-item';
      item.innerHTML = `
        <div class="leaderboard-name">
          <div class="chaser-dot"></div>
          <span>Chaser #${cid}</span>
        </div>
        <div class="leaderboard-kills">${kills} ${kills === 1 ? 'kill' : 'kills'}</div>
      `;
      this.leaderboardList.appendChild(item);
    });
  }

  buildTimelineEvents() {
    this.eventsList.innerHTML = '';
    const captureEvents = this.matchData.capture_events || [];

    if (captureEvents.length === 0) {
      this.eventsList.innerHTML = '<p class="empty-state">No capture events in this match.</p>';
      return;
    }

    captureEvents.forEach((ev) => {
      const item = document.createElement('div');
      item.className = 'event-item';
      item.style.cursor = 'pointer';
      item.title = `Click to jump to turn ${ev.turn}`;
      item.innerHTML = `
        <span class="event-turn">Turn ${ev.turn}</span>
        <span class="event-text"><strong>Chaser #${ev.chaser_id}</strong> captured <span>Runner #${ev.runner_id}</span></span>
      `;
      item.addEventListener('click', () => {
        const frameIdx = this.frames.findIndex((f) => f.turn === ev.turn);
        if (frameIdx !== -1) {
          this.pause();
          this.seekTo(frameIdx);
        }
      });
      this.eventsList.appendChild(item);
    });
  }

  togglePlay() {
    if (this.isPlaying) {
      this.pause();
    } else {
      this.play();
    }
  }

  play() {
    if (this.frames.length === 0) return;
    if (this.currentFrameIdx >= this.frames.length - 1) {
      this.currentFrameIdx = 0;
    }
    this.isPlaying = true;
    this.btnPlay.textContent = '⏸';
    this.btnPlay.title = 'Pause (Space)';
  }

  pause() {
    this.isPlaying = false;
    this.btnPlay.textContent = '▶';
    this.btnPlay.title = 'Play (Space)';
  }

  seekTo(index) {
    if (this.frames.length === 0) return;
    this.currentFrameIdx = Math.max(0, Math.min(this.frames.length - 1, index));
    this.updateUI();
  }

  stepFrame(delta) {
    this.pause();
    this.seekTo(this.currentFrameIdx + delta);
  }

  updateUI() {
    if (!this.frames || this.frames.length === 0) return;
    const currentFrame = this.frames[this.currentFrameIdx];
    const turn = currentFrame.turn;
    const maxTurns = this.matchData?.config?.max_turns || 10000;
    const totalRunners = this.matchData?.total_runners || 10;
    const activeRunners = currentFrame.active_runners_count ?? Object.keys(currentFrame.runners).length;

    this.slider.value = this.currentFrameIdx;
    this.currentTurnLabel.textContent = turn;
    const pct = Math.round((turn / maxTurns) * 100);
    this.turnPercentLabel.textContent = `${pct}%`;

    this.runnersAliveCount.textContent = `${activeRunners} / ${totalRunners}`;
    const progressPct = (activeRunners / totalRunners) * 100;
    this.runnersProgressBar.style.width = `${progressPct}%`;
  }

  renderLoop(timestamp) {
    if (!this.lastTimestamp) this.lastTimestamp = timestamp;
    const deltaMs = timestamp - this.lastTimestamp;
    this.lastTimestamp = timestamp;

    if (this.isPlaying && this.frames.length > 0) {
      if (this.playbackSpeed >= 999) {
        this.currentFrameIdx = Math.min(this.frames.length - 1, this.currentFrameIdx + 10);
      } else {
        const framesPerSec = 60 * this.playbackSpeed;
        const msPerFrame = 1000 / framesPerSec;
        this.frameAccumulator += deltaMs;

        while (this.frameAccumulator >= msPerFrame) {
          this.frameAccumulator -= msPerFrame;
          if (this.currentFrameIdx < this.frames.length - 1) {
            this.currentFrameIdx++;
            this.checkAndSpawnParticles(this.frames[this.currentFrameIdx]);
          } else {
            if (this.isLooping) {
              this.currentFrameIdx = 0;
            } else {
              this.pause();
              break;
            }
          }
        }
      }
      this.updateUI();
    }

    this.draw();
    requestAnimationFrame((ts) => this.renderLoop(ts));
  }

  checkAndSpawnParticles(frame) {
    if (!frame.captured_this_turn) return;
    frame.captured_this_turn.forEach((ev) => {
      for (let i = 0; i < 20; i++) {
        const angle = Math.random() * Math.PI * 2;
        const speed = 0.02 + Math.random() * 0.06;
        this.activeParticles.push({
          x: ev.x,
          y: ev.y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed,
          life: 1.0,
          color: '#f59e0b',
        });
      }
    });
  }

  toCanvas(x, y) {
    const margin = 24;
    const size = this.canvasSize - margin * 2;
    const cx = margin + x * size;
    const cy = margin + (1.0 - y) * size; // (0,0) is bottom-left
    return { cx, cy, size, margin };
  }

  draw() {
    const size = this.canvasSize;
    const ctx = this.ctx;
    ctx.clearRect(0, 0, size, size);

    if (!this.frames || this.frames.length === 0) {
      this.drawEmptyState();
      return;
    }

    const currentFrame = this.frames[this.currentFrameIdx];
    const { margin, size: fieldSize } = this.toCanvas(0, 0);

    // 1. Field Background & Border
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(margin, margin, fieldSize, fieldSize);

    // 2. Grid lines
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    for (let g = 1; g < 5; g++) {
      const gx = margin + (fieldSize * g) / 5;
      const gy = margin + (fieldSize * g) / 5;
      ctx.beginPath();
      ctx.moveTo(gx, margin);
      ctx.lineTo(gx, margin + fieldSize);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(margin, gy);
      ctx.lineTo(margin + fieldSize, gy);
      ctx.stroke();
    }

    // Border
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 2;
    ctx.strokeRect(margin, margin, fieldSize, fieldSize);

    // 3. Movement Trails (only for active runners and chasers)
    if (this.showTrails) {
      this.drawTrails(fieldSize, currentFrame);
    }

    // 4. Capture Rings
    if (this.showCaptureRing) {
      const capDist = this.matchData?.config?.capture_distance || 0.02;
      const pixelRadius = capDist * fieldSize;

      ctx.strokeStyle = 'rgba(244, 63, 94, 0.25)';
      ctx.fillStyle = 'rgba(244, 63, 94, 0.04)';
      ctx.lineWidth = 1.5;

      for (const [cid, pos] of Object.entries(currentFrame.chasers || {})) {
        const { cx, cy } = this.toCanvas(pos[0], pos[1]);
        ctx.beginPath();
        ctx.arc(cx, cy, pixelRadius, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }

    // 5. Draw Runners (Cyan)
    for (const [rid, pos] of Object.entries(currentFrame.runners || {})) {
      const { cx, cy } = this.toCanvas(pos[0], pos[1]);

      // Outer glow
      const glowGrad = ctx.createRadialGradient(cx, cy, 2, cx, cy, 14);
      glowGrad.addColorStop(0, 'rgba(6, 182, 212, 0.8)');
      glowGrad.addColorStop(1, 'rgba(6, 182, 212, 0)');
      ctx.fillStyle = glowGrad;
      ctx.beginPath();
      ctx.arc(cx, cy, 14, 0, Math.PI * 2);
      ctx.fill();

      // Entity Body
      ctx.fillStyle = '#06b6d4';
      ctx.beginPath();
      ctx.arc(cx, cy, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Label
      if (this.showLabels) {
        ctx.fillStyle = '#67e8f9';
        ctx.font = '10px JetBrains Mono, monospace';
        ctx.textAlign = 'center';
        ctx.fillText(`R${rid}`, cx, cy - 9);
      }
    }

    // 6. Draw Chasers (Rose)
    for (const [cid, pos] of Object.entries(currentFrame.chasers || {})) {
      const { cx, cy } = this.toCanvas(pos[0], pos[1]);

      // Outer glow
      const glowGrad = ctx.createRadialGradient(cx, cy, 3, cx, cy, 18);
      glowGrad.addColorStop(0, 'rgba(244, 63, 94, 0.9)');
      glowGrad.addColorStop(1, 'rgba(244, 63, 94, 0)');
      ctx.fillStyle = glowGrad;
      ctx.beginPath();
      ctx.arc(cx, cy, 18, 0, Math.PI * 2);
      ctx.fill();

      // Entity Body
      ctx.fillStyle = '#f43f5e';
      ctx.beginPath();
      ctx.arc(cx, cy, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Label
      if (this.showLabels) {
        ctx.fillStyle = '#fda4af';
        ctx.font = 'bold 11px JetBrains Mono, monospace';
        ctx.textAlign = 'center';
        ctx.fillText(`C${cid}`, cx, cy - 11);
      }
    }

    // 7. Render Particles
    this.renderParticles();
  }

  drawTrails(fieldSize, currentFrame) {
    const ctx = this.ctx;
    const trailLookback = 15;
    const startIdx = Math.max(0, this.currentFrameIdx - trailLookback);

    // Chasers trails
    const numChasers = this.matchData?.config?.num_chasers || 5;
    for (let cid = 0; cid < numChasers; cid++) {
      ctx.beginPath();
      let first = true;
      for (let f = startIdx; f <= this.currentFrameIdx; f++) {
        const frame = this.frames[f];
        const pos = frame.chasers?.[cid] || frame.chasers?.[String(cid)];
        if (pos) {
          const { cx, cy } = this.toCanvas(pos[0], pos[1]);
          if (first) {
            ctx.moveTo(cx, cy);
            first = false;
          } else {
            ctx.lineTo(cx, cy);
          }
        }
      }
      ctx.strokeStyle = 'rgba(244, 63, 94, 0.4)';
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    // Runners trails (ONLY for runners alive in current frame - no leftover tails)
    const activeRunnerIds = new Set(Object.keys(currentFrame.runners || {}).map((id) => String(id)));

    for (const rid of activeRunnerIds) {
      ctx.beginPath();
      let first = true;
      for (let f = startIdx; f <= this.currentFrameIdx; f++) {
        const frame = this.frames[f];
        const pos = frame.runners?.[rid] || frame.runners?.[parseInt(rid, 10)];
        if (pos) {
          const { cx, cy } = this.toCanvas(pos[0], pos[1]);
          if (first) {
            ctx.moveTo(cx, cy);
            first = false;
          } else {
            ctx.lineTo(cx, cy);
          }
        }
      }
      ctx.strokeStyle = 'rgba(6, 182, 212, 0.35)';
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
  }

  renderParticles() {
    const ctx = this.ctx;
    for (let i = this.activeParticles.length - 1; i >= 0; i--) {
      const p = this.activeParticles[i];
      p.x += p.vx * 0.016;
      p.y += p.vy * 0.016;
      p.life -= 0.03;

      if (p.life <= 0) {
        this.activeParticles.splice(i, 1);
        continue;
      }

      const { cx, cy } = this.toCanvas(p.x, p.y);
      ctx.fillStyle = `rgba(245, 158, 11, ${p.life})`;
      ctx.beginPath();
      ctx.arc(cx, cy, 3 * p.life, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  drawEmptyState() {
    const ctx = this.ctx;
    ctx.fillStyle = '#1e293b';
    ctx.font = '16px Outfit, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Load a match log JSON or drag & drop here to view replay', this.canvasSize / 2, this.canvasSize / 2);
  }

  takeSnapshot() {
    const link = document.createElement('a');
    link.download = `tag_battle_turn_${this.frames[this.currentFrameIdx]?.turn || 0}.png`;
    link.href = this.canvas.toDataURL('image/png');
    link.click();
  }
}

// Initialize on load
window.addEventListener('DOMContentLoaded', () => {
  window.visualizer = new TagBattleVisualizer();
});
