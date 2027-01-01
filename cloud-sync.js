/* SIDEQUEST 2027 private cloud sync — Supabase Auth, database and private media storage. */
(() => {
  'use strict';
  const config = window.SQ_SUPABASE_CONFIG;
  const DATA_KEY = 'sidequest-2027-v1';
  const META_KEY = 'sidequest-2027-cloud-meta-v1';
  const MEDIA_DB = 'sidequest-media-v1';
  const BUCKET = config?.bucket || 'sidequest-media';
  const TABLE = config?.table || 'sidequest_user_data';
  const $ = (s, root=document) => root.querySelector(s);
  let client = null, user = null, saveTimer = null, busy = false, saveAgain = false;
  let applyingCloud = false, lastCloudAt = null, modal = null, statusButton = null;
  let statusMessage = 'Cloud sync is not connected';

  function localData() {
    try { return JSON.parse(localStorage.getItem(DATA_KEY) || 'null'); }
    catch (_) { return null; }
  }
  function hasLocalProgress(value) {
    return !!value && (
      (Array.isArray(value.logs) && value.logs.length > 0) ||
      Object.keys(value.taskState || {}).length > 0 ||
      Object.keys(value.goalOverrides || {}).length > 0 ||
      Object.keys(value.settings || {}).length > 0 ||
      Object.keys(value.schedule || {}).length > 0
    );
  }
  function stringify(value) { try { return JSON.stringify(value); } catch (_) { return ''; } }
  function mergeData(local, remote) {
    const merged = { ...(remote || {}), ...(local || {}) };
    const byId = new Map();
    for (const log of (remote?.logs || [])) byId.set(log.id || stringify(log), log);
    for (const log of (local?.logs || [])) byId.set(log.id || stringify(log), log);
    merged.logs = [...byId.values()].sort((a,b) => String(a.date || '').localeCompare(String(b.date || '')));
    merged.taskState = { ...(remote?.taskState || {}), ...(local?.taskState || {}) };
    merged.goalOverrides = { ...(remote?.goalOverrides || {}), ...(local?.goalOverrides || {}) };
    merged.settings = { ...(remote?.settings || {}), ...(local?.settings || {}) };
    merged.schedule = { ...(remote?.schedule || {}), ...(local?.schedule || {}) };
    return merged;
  }
  function setLocalData(value) {
    applyingCloud = true;
    try { localStorage.setItem(DATA_KEY, JSON.stringify(value)); }
    finally { applyingCloud = false; }
  }
  function renderStatus(state, message) {
    if (message) statusMessage = message;
    if (!statusButton) return;
    statusButton.dataset.state = state || (user ? 'idle' : 'local');
    statusButton.textContent = state === 'synced' ? 'Synced' : state === 'syncing' ? 'Syncing…' : user ? 'Cloud account' : 'Sign in to sync';
    statusButton.title = statusMessage;
    statusButton.setAttribute('aria-label', statusMessage);
  }
  function ensureUi() {
    if (!document.querySelector('.sq-cloud-button')) {
      const actions = $('.top-actions');
      if (actions) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'sq-cloud-button'; b.dataset.state = 'local';
        b.textContent = 'Sign in to sync'; b.title = statusMessage;
        b.addEventListener('click', openModal); actions.appendChild(b); statusButton = b;
      }
    } else statusButton = document.querySelector('.sq-cloud-button');
    if (!$('#sqCloudOverlay')) {
      const overlay = document.createElement('div');
      overlay.id = 'sqCloudOverlay'; overlay.className = 'sq-cloud-overlay'; overlay.hidden = true;
      overlay.innerHTML = `
        <section class="sq-cloud-dialog" role="dialog" aria-modal="true" aria-labelledby="sqCloudTitle">
          <h2 id="sqCloudTitle">Your SIDEQUEST account</h2>
          <p id="sqCloudIntro">Sign in to keep your goals, schedules and journal backed up privately and available across devices.</p>
          <div id="sqCloudSignedOut">
            <label for="sqCloudEmail">Email</label>
            <input id="sqCloudEmail" type="email" autocomplete="email" placeholder="you@example.com">
            <label for="sqCloudPassword">Password</label>
            <input id="sqCloudPassword" type="password" autocomplete="current-password" placeholder="At least 8 characters">
            <div class="sq-cloud-actions">
              <button class="btn btn-primary" id="sqCloudSignIn" type="button">Sign in</button>
              <button class="btn btn-secondary" id="sqCloudSignUp" type="button">Create account</button>
            </div>
          </div>
          <div id="sqCloudSignedIn" hidden>
            <p id="sqCloudAccount" style="font-weight:700;color:var(--forest)"></p>
            <p id="sqCloudSyncDetail">Your private data is connected.</p>
            <div class="sq-cloud-actions">
              <button class="btn btn-secondary" id="sqCloudSyncNow" type="button">Sync now</button>
              <button class="btn btn-outline" id="sqCloudSignOut" type="button">Sign out</button>
            </div>
          </div>
          <div class="sq-cloud-message" id="sqCloudMessage" role="status"></div>
          <div class="sq-cloud-foot">Your publishable key is public by design. Private records are protected by your account and database/storage Row Level Security. Keep exporting backups too.</div>
          <div class="sq-cloud-actions"><button class="btn btn-outline" id="sqCloudClose" type="button">Close</button></div>
        </section>`;
      document.body.appendChild(overlay); modal = overlay;
      overlay.addEventListener('click', e => { if (e.target === overlay) closeModal(); });
      $('#sqCloudClose', overlay).addEventListener('click', closeModal);
      $('#sqCloudSignIn', overlay).addEventListener('click', signIn);
      $('#sqCloudSignUp', overlay).addEventListener('click', signUp);
      $('#sqCloudSyncNow', overlay).addEventListener('click', () => syncNow(true));
      $('#sqCloudSignOut', overlay).addEventListener('click', signOut);
    } else modal = $('#sqCloudOverlay');
  }
  function showMessage(message, error=false) {
    const el = $('#sqCloudMessage');
    if (el) { el.textContent = message || ''; el.classList.toggle('error', !!error); }
  }
  function openModal() { ensureUi(); if (!modal) return; modal.hidden = false; showMessage(''); updateAccountUi(); }
  function closeModal() { if (modal) modal.hidden = true; }
  function updateAccountUi() {
    if (!modal) return;
    $('#sqCloudSignedOut').hidden = !!user;
    $('#sqCloudSignedIn').hidden = !user;
    $('#sqCloudIntro').textContent = user
      ? 'Your SIDEQUEST data is saved to your private account. Sign in with this same email on your other devices.'
      : 'Sign in to keep your goals, schedules and journal backed up privately and available across devices.';
    $('#sqCloudAccount').textContent = user?.email || '';
    $('#sqCloudSyncDetail').textContent = lastCloudAt ? 'Last cloud sync: ' + new Date(lastCloudAt).toLocaleString() : statusMessage;
  }
  function requiredClient() {
    if (!config?.url || !config?.publishableKey || !window.supabase?.createClient)
      throw new Error('Cloud sync configuration is incomplete. Please contact the app owner.');
    if (!client) client = window.supabase.createClient(config.url, config.publishableKey, {
      auth: { autoRefreshToken: true, persistSession: true, detectSessionInUrl: true }
    });
    return client;
  }
  async function signIn() {
    try {
      const email = $('#sqCloudEmail')?.value.trim(), password = $('#sqCloudPassword')?.value;
      if (!email || !password) return showMessage('Enter your email and password.', true);
      showMessage('Signing in…');
      const { error } = await requiredClient().auth.signInWithPassword({ email, password });
      if (error) throw error;
      showMessage('Signed in. Preparing your private data…');
    } catch (e) { showMessage(e.message || 'Sign-in failed.', true); }
  }
  async function signUp() {
    try {
      const email = $('#sqCloudEmail')?.value.trim(), password = $('#sqCloudPassword')?.value;
      if (!email || !password) return showMessage('Enter your email and password.', true);
      if (password.length < 8) return showMessage('Use a password with at least 8 characters.', true);
      showMessage('Creating your account…');
      const { data, error } = await requiredClient().auth.signUp({
        email, password, options: { emailRedirectTo: window.location.href }
      });
      if (error) throw error;
      if (!data.session) showMessage('Account created. Check your email to confirm it, then return here and sign in.');
      else showMessage('Account created. Preparing your private data…');
    } catch (e) { showMessage(e.message || 'Account creation failed.', true); }
  }
  async function signOut() {
    try {
      await requiredClient().auth.signOut();
      user = null; lastCloudAt = null;
      renderStatus('local', 'Signed out. Your local browser copy is still available.');
      updateAccountUi(); showMessage('Signed out. Local data remains on this device.');
    } catch (e) { showMessage(e.message || 'Could not sign out.', true); }
  }
  function openMediaDb() {
    return new Promise((resolve, reject) => {
      if (!('indexedDB' in window)) return reject(new Error('This browser does not support IndexedDB.'));
      const req = indexedDB.open(MEDIA_DB, 1);
      req.onupgradeneeded = () => {
        if (!req.result.objectStoreNames.contains('media')) req.result.createObjectStore('media', { keyPath: 'id' });
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error('Could not open the local media database.'));
    });
  }
  async function readAllMedia() {
    const db = await openMediaDb();
    try {
      return await new Promise((resolve,reject) => {
        const req = db.transaction('media','readonly').objectStore('media').getAll();
        req.onsuccess = () => resolve(req.result || []); req.onerror = () => reject(req.error);
      });
    } finally { db.close(); }
  }
  async function hasMedia(id) {
    const db = await openMediaDb();
    try {
      return await new Promise((resolve,reject) => {
        const req = db.transaction('media','readonly').objectStore('media').get(id);
        req.onsuccess = () => resolve(!!req.result); req.onerror = () => reject(req.error);
      });
    } finally { db.close(); }
  }
  async function saveMediaRecord(record) {
    const db = await openMediaDb();
    try {
      await new Promise((resolve,reject) => {
        const tx = db.transaction('media','readwrite');
        tx.objectStore('media').put(record);
        tx.oncomplete = resolve; tx.onerror = () => reject(tx.error);
      });
    } finally { db.close(); }
  }
  function referencedMedia(value) {
    const refs = new Map();
    for (const log of (value?.logs || [])) for (const file of (log.media || []))
      if (file?.id) refs.set(file.id, file);
    return [...refs.values()];
  }
  async function uploadMedia(value) {
    const refs = referencedMedia(value);
    if (!refs.length) return;
    const records = await readAllMedia(), lookup = new Map(records.map(x => [x.id, x]));
    for (const ref of refs) {
      const rec = lookup.get(ref.id);
      if (!rec?.blob) continue;
      const { error } = await client.storage.from(BUCKET).upload(user.id + '/' + ref.id, rec.blob, {
        upsert: true, contentType: ref.type || rec.type || 'application/octet-stream', cacheControl: '3600'
      });
      if (error) throw error;
    }
  }
  async function downloadMissingMedia(value) {
    for (const ref of referencedMedia(value)) {
      if (await hasMedia(ref.id)) continue;
      const { data, error } = await client.storage.from(BUCKET).download(user.id + '/' + ref.id);
      if (error) { console.warn('SIDEQUEST media restore skipped:', ref.name || ref.id, error.message); continue; }
      await saveMediaRecord({
        id: ref.id, name: ref.name || 'Attachment', type: ref.type || data.type || 'application/octet-stream',
        blob: data, createdAt: new Date().toISOString()
      });
    }
  }
  async function syncNow(showFeedback=false) {
    if (!user) { if (showFeedback) openModal(); return; }
    if (busy) { saveAgain = true; return; }
    busy = true; renderStatus('syncing', 'Saving your SIDEQUEST data to your private account…');
    try {
      const value = localData() || {};
      await uploadMedia(value);
      const now = new Date().toISOString();
      const { error } = await client.from(TABLE).upsert({ user_id: user.id, data: value, updated_at: now }, { onConflict: 'user_id' });
      if (error) throw error;
      lastCloudAt = now; localStorage.setItem(META_KEY, now);
      renderStatus('synced', 'Your goals, schedules, logs and attachments are backed up.');
      if (showFeedback) {
        showMessage('Everything is synced.');
        window.setTimeout(() => { if (modal && !modal.hidden) closeModal(); }, 1600);
      }
      updateAccountUi();
    } catch (e) {
      console.error('SIDEQUEST cloud sync:', e);
      renderStatus('error', e.message || 'Cloud sync failed.');
      if (showFeedback) showMessage(e.message || 'Cloud sync failed. Your local copy is safe.', true);
    } finally {
      busy = false;
      if (saveAgain) { saveAgain = false; scheduleSync(); }
    }
  }
  function scheduleSync() {
    if (!user) return;
    clearTimeout(saveTimer); renderStatus('syncing', 'A change is waiting to sync…');
    saveTimer = setTimeout(() => syncNow(false), 1200);
  }
  async function initializeForUser(nextUser) {
    user = nextUser; renderStatus('syncing', 'Checking your private SIDEQUEST backup…'); updateAccountUi();
    try {
      const { data: row, error } = await client.from(TABLE).select('data,updated_at').eq('user_id', user.id).maybeSingle();
      if (error) throw error;
      const local = localData() || {};
      let chosen = local, needsReload = false, mergedFromBoth = false;
      if (row?.data) {
        chosen = hasLocalProgress(local) ? mergeData(local, row.data) : row.data;
        mergedFromBoth = hasLocalProgress(local) && stringify(chosen) !== stringify(row.data);
        if (stringify(chosen) !== stringify(local)) { setLocalData(chosen); needsReload = true; }
        await downloadMissingMedia(chosen);
        lastCloudAt = row.updated_at || null;
        if (mergedFromBoth) await syncNow(false);
      } else if (hasLocalProgress(local)) {
        await syncNow(false);
      } else {
        const { error: insertError } = await client.from(TABLE).upsert({
          user_id: user.id, data: local, updated_at: new Date().toISOString()
        }, { onConflict: 'user_id' });
        if (insertError) throw insertError;
      }
      if (needsReload) {
        sessionStorage.setItem('sq-cloud-restore-reload', '1');
        window.location.reload(); return;
      }
      sessionStorage.removeItem('sq-cloud-restore-reload');
      renderStatus('synced', 'Connected. Your private data is available on this device.');
      updateAccountUi();
    } catch (e) {
      console.error('SIDEQUEST cloud initialization:', e);
      renderStatus('error', e.message || 'Cloud connection failed.');
      showMessage(e.message || 'Could not load your cloud data. Local records are unchanged.', true);
    }
  }
  function installStorageHook() {
    const original = Storage.prototype.setItem;
    Storage.prototype.setItem = function(key, value) {
      const result = original.apply(this, arguments);
      if (this === localStorage && key === DATA_KEY && !applyingCloud) scheduleSync();
      return result;
    };
  }
  function init() {
    ensureUi(); installStorageHook();
    try { requiredClient(); }
    catch (e) {
      renderStatus('error', e.message);
      statusButton?.addEventListener('click', () => { openModal(); showMessage(e.message, true); }, { once: true });
      return;
    }
    client.auth.onAuthStateChange((event, session) => {
      setTimeout(() => {
        if (session?.user && ['INITIAL_SESSION','SIGNED_IN','TOKEN_REFRESHED'].includes(event)) {
          if (!user || user.id !== session.user.id) initializeForUser(session.user);
        } else if (!session?.user && event === 'SIGNED_OUT') {
          user = null; renderStatus('local', 'Signed out. Local browser storage remains active.'); updateAccountUi();
        }
      }, 0);
    });
    client.auth.getSession().then(({data, error}) => {
      if (error) throw error;
      if (data.session?.user) initializeForUser(data.session.user);
    }).catch(e => {
      console.error('SIDEQUEST auth session:', e);
      renderStatus('error', e.message || 'Could not check cloud session.');
    });
    window.addEventListener('online', () => { if (user) syncNow(false); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once:true });
  else init();
})();
