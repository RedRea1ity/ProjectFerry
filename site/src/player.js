(() => {
  const dialog = document.querySelector('#bonus-track');
  const bgm = document.querySelector('#bonus-audio');
  const bgmStatus = document.querySelector('#bonus-audio-status');
  const tpl = document.querySelector('#transport-template');
  if (!dialog || !bgm) return;
  bgm.volume = 0.55;

  function clock(seconds) {
    const whole = Math.floor(seconds || 0);
    return `${String(Math.floor(whole / 60)).padStart(2, '0')}:${String(whole % 60).padStart(2, '0')}`;
  }

  if (tpl) {
    const controls = tpl.content.firstElementChild.cloneNode(true);
    const play = controls.querySelector('.play-key'), mute = controls.querySelector('.mute-key');
    const seek = controls.querySelector('.seek'), volume = controls.querySelector('.volume');
    const lcd = controls.querySelector('.deck-lcd');
    controls.setAttribute('aria-label', bgm.getAttribute('aria-label') || '彩蛋背景音乐');
    for (const control of [play, mute, seek, volume]) control.setAttribute('aria-controls', bgm.id);

    function syncTime() {
      const duration = Number.isFinite(bgm.duration) ? bgm.duration : 0;
      seek.disabled = !duration;
      seek.max = String(duration);
      seek.value = String(bgm.currentTime);
      const now = clock(bgm.currentTime);
      lcd.textContent = now;
      seek.setAttribute('aria-valuetext', `${now} / ${clock(duration)}`);
    }
    function syncPlay() {
      const playing = !bgm.paused && !bgm.ended;
      play.classList.toggle('playing', playing);
      play.title = playing ? '暂停' : '播放';
      play.setAttribute('aria-label', play.title);
    }
    function syncVolume() {
      const silent = bgm.muted || bgm.volume === 0;
      volume.value = String(Math.round(bgm.volume * 100));
      volume.setAttribute('aria-valuetext', volume.value + '%');
      mute.setAttribute('aria-pressed', String(silent));
      mute.title = silent ? '取消静音' : '静音';
    }
    play.addEventListener('click', () => {
      if (!bgm.paused && !bgm.ended) { bgm.pause(); return; }
      bgm.play().catch(error => {
        if (error.name !== 'AbortError' && bgmStatus) bgmStatus.textContent = '未能播放这首音频，请再试一次。';
      });
    });
    mute.addEventListener('click', () => {
      if (bgm.volume === 0) { bgm.volume = 0.55; bgm.muted = false; }
      else bgm.muted = !bgm.muted;
    });
    volume.addEventListener('input', () => { bgm.volume = volume.valueAsNumber / 100; bgm.muted = false; syncVolume(); });
    seek.addEventListener('input', () => { if (!seek.disabled) bgm.currentTime = seek.valueAsNumber; });
    for (const event of ['loadedmetadata', 'durationchange', 'timeupdate', 'seeked', 'emptied']) bgm.addEventListener(event, syncTime);
    for (const event of ['play', 'pause', 'ended', 'emptied', 'error']) bgm.addEventListener(event, syncPlay);
    bgm.addEventListener('volumechange', syncVolume);
    syncTime(); syncPlay(); syncVolume();
    bgm.after(controls);
    bgm.controls = false;
    bgm.hidden = true;
  }

  dialog.addEventListener('bonusplay', () => {
    bgm.currentTime = 0;
    if (bgmStatus) bgmStatus.textContent = '';
    bgm.play().catch(error => {
      if (dialog.open && error.name !== 'AbortError' && bgmStatus) bgmStatus.textContent = '点播放键收听彩蛋音乐。';
    });
  });
  bgm.addEventListener('playing', () => { if (bgmStatus) bgmStatus.textContent = ''; });
  dialog.addEventListener('close', () => {
    if (!dialog.open) bgm.pause();
  });
})();
