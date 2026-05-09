(() => {
  const roomId = window.STUDYSYNC_ROOM_ID;
  if (!roomId) return;

  const wsScheme = window.location.protocol === "https:" ? "wss" : "ws";
  const wsBase = `${wsScheme}://${window.location.host}`;

  const chatBox = document.getElementById("chatBox");
  const chatInput = document.getElementById("chatInput");
  const chatSend = document.getElementById("chatSend");
  const chatStatus = document.getElementById("chatStatus");
  const chatSearch = document.getElementById("chatSearch");
  const clearChatSearch = document.getElementById("clearChatSearch");
  const copyChat = document.getElementById("copyChat");
  const jumpLatestChat = document.getElementById("jumpLatestChat");

  const notesArea = document.getElementById("notesArea");
  const notesVersionEl = document.getElementById("notesVersion");
  const notesStatus = document.getElementById("notesStatus");
  const notesWordCount = document.getElementById("notesWordCount");
  const copyNotes = document.getElementById("copyNotes");
  const downloadNotes = document.getElementById("downloadNotes");
  const askSelectedNotes = document.getElementById("askSelectedNotes");
  const pdfNotesForm = document.getElementById("pdfNotesForm");
  const pdfNotesInput = document.getElementById("pdfNotesInput");
  const pdfNotesButton = document.getElementById("pdfNotesButton");
  const pdfNotesStatus = document.getElementById("pdfNotesStatus");

  const pomoTime = document.getElementById("pomoTime");
  const pomoPhase = document.getElementById("pomoPhase");
  const pomoStatus = document.getElementById("pomoStatus");
  const pomoStart = document.getElementById("pomoStart");
  const pomoPause = document.getElementById("pomoPause");
  const pomoReset = document.getElementById("pomoReset");
  const pomoMinutes = document.getElementById("pomoMinutes");
  const pomoSet = document.getElementById("pomoSet");
  const phaseFocus = document.getElementById("phaseFocus");
  const phaseBreak = document.getElementById("phaseBreak");
  const roomWorkspace = document.getElementById("roomWorkspace");
  const resetRoomLayout = document.getElementById("resetRoomLayout");
  const copyRoomLink = document.getElementById("copyRoomLink");
  const toggleFocusMode = document.getElementById("toggleFocusMode");
  const toggleLayoutLock = document.getElementById("toggleLayoutLock");
  const taskForm = document.getElementById("taskForm");
  const taskInput = document.getElementById("taskInput");
  const taskList = document.getElementById("taskList");
  const taskProgress = document.getElementById("taskProgress");
  const clearDoneTasks = document.getElementById("clearDoneTasks");
  const addRevisionTasks = document.getElementById("addRevisionTasks");

  initRoomLayout();
  initRoomTools();
  initTasks();

  function appendMessage({ user, text, is_ai, created_at }) {
    const msg = document.createElement("div");
    msg.className = `ss-msg ${is_ai ? "ss-ai" : "ss-user"}`;
    const t = created_at ? new Date(created_at) : new Date();
    msg.innerHTML = `
      <div class="d-flex justify-content-between">
        <div class="fw-semibold">${escapeHtml(user || "Unknown")}</div>
        <div class="ss-muted ss-mono" style="font-size:.85rem;">${t.toLocaleTimeString()}</div>
      </div>
      <div style="white-space:pre-wrap">${escapeHtml(text || "")}</div>
    `;
    chatBox.appendChild(msg);
    applyChatSearch();
    scrollChatToEnd();
  }

  function scrollChatToEnd() {
    if (!chatBox) return;
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  requestAnimationFrame(scrollChatToEnd);
  window.addEventListener("load", scrollChatToEnd);

  function escapeHtml(s) {
    return (s || "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function initRoomTools() {
    if (copyRoomLink) {
      copyRoomLink.addEventListener("click", async () => {
        const ok = await copyText(window.location.href);
        setButtonFlash(copyRoomLink, ok ? "Copied" : "Copy failed");
      });
    }

    if (toggleFocusMode) {
      toggleFocusMode.addEventListener("click", () => {
        document.body.classList.toggle("ss-focus-mode");
        const enabled = document.body.classList.contains("ss-focus-mode");
        toggleFocusMode.innerHTML = enabled
          ? '<i class="bi bi-fullscreen-exit"></i> Exit Focus'
          : '<i class="bi bi-fullscreen"></i> Focus Mode';
      });
    }

    if (chatSearch) {
      chatSearch.addEventListener("input", applyChatSearch);
    }
    if (clearChatSearch) {
      clearChatSearch.addEventListener("click", () => {
        chatSearch.value = "";
        applyChatSearch();
        chatSearch.focus();
      });
    }
    if (copyChat) {
      copyChat.addEventListener("click", async () => {
        const transcript = Array.from(chatBox.querySelectorAll(".ss-msg"))
          .map((msg) => msg.innerText.trim())
          .filter(Boolean)
          .join("\n\n");
        const ok = await copyText(transcript);
        setButtonFlash(copyChat, ok ? "Copied" : "Copy failed");
      });
    }
    if (jumpLatestChat) {
      jumpLatestChat.addEventListener("click", scrollChatToEnd);
    }

    if (copyNotes) {
      copyNotes.addEventListener("click", async () => {
        const ok = await copyText(notesArea.value || "");
        setButtonFlash(copyNotes, ok ? "Copied" : "Copy failed");
      });
    }

    if (downloadNotes) {
      downloadNotes.addEventListener("click", () => {
        const stamp = new Date().toISOString().slice(0, 10);
        const blob = new Blob([notesArea.value || ""], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `studysync-room-${roomId}-notes-${stamp}.txt`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
        setButtonFlash(downloadNotes, "Downloaded");
      });
    }
    if (askSelectedNotes) {
      askSelectedNotes.addEventListener("click", () => {
        const selected = notesArea.value.slice(notesArea.selectionStart, notesArea.selectionEnd).trim();
        if (!selected) {
          setButtonFlash(askSelectedNotes, "Select text");
          return;
        }
        chatInput.value = `?Explain this from my notes:\n\n${selected}`;
        chatInput.focus();
        setButtonFlash(askSelectedNotes, "Moved to chat");
      });
    }

    document.querySelectorAll("[data-note-template]").forEach((button) => {
      button.addEventListener("click", () => {
        insertSharedText(noteTemplate(button.dataset.noteTemplate));
        setButtonFlash(button, "Added");
      });
    });

    updateNoteStats();
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return false;
    }
  }

  function setButtonFlash(button, label) {
    const original = button.innerHTML;
    button.innerHTML = label;
    window.setTimeout(() => {
      button.innerHTML = original;
    }, 1100);
  }

  function applyChatSearch() {
    if (!chatSearch || !chatBox) return;
    const query = chatSearch.value.trim().toLowerCase();
    chatBox.querySelectorAll(".ss-msg").forEach((msg) => {
      const match = !query || msg.textContent.toLowerCase().includes(query);
      msg.classList.toggle("ss-msg-hidden", !match);
    });
  }

  function updateNoteStats() {
    if (!notesWordCount || !notesArea) return;
    const words = (notesArea.value.trim().match(/\S+/g) || []).length;
    notesWordCount.textContent = String(words);
  }

  function noteTemplate(type) {
    const date = new Date().toLocaleDateString();
    const templates = {
      cornell: `\n\n## Cornell Notes - ${date}\n\n### Cues / Questions\n- \n\n### Notes\n- \n\n### Summary\n- \n`,
      revision: `\n\n## Revision Checklist - ${date}\n\n- [ ] Key definitions reviewed\n- [ ] Important formulas/examples practiced\n- [ ] Weak topics marked\n- [ ] Doubts asked in chat\n- [ ] Quick recap completed\n`,
      doubts: `\n\n## Doubt Tracker - ${date}\n\n| Doubt | Status | Answer / Next step |\n| --- | --- | --- |\n|  | Open |  |\n`,
    };
    return templates[type] || "";
  }

  function insertSharedText(text) {
    if (!text || notesSocket.readyState !== 1) {
      setNotesStatus("Not connected yet");
      return false;
    }
    const start = notesArea.selectionStart ?? notesArea.value.length;
    notesArea.value = notesArea.value.slice(0, start) + text + notesArea.value.slice(start);
    notesArea.selectionStart = start + text.length;
    notesArea.selectionEnd = start + text.length;
    notesArea.dispatchEvent(new Event("input", { bubbles: true }));
    notesArea.focus();
    return true;
  }

  function initTasks() {
    if (!taskForm || !taskInput || !taskList || !taskProgress) return;
    const taskKey = `studysync.room.${roomId}.tasks`;
    let tasks = loadTasks();

    function loadTasks() {
      try {
        return JSON.parse(localStorage.getItem(taskKey) || "[]") || [];
      } catch {
        return [];
      }
    }

    function saveTasks() {
      localStorage.setItem(taskKey, JSON.stringify(tasks));
    }

    function renderTasks() {
      taskList.innerHTML = "";
      const done = tasks.filter((task) => task.done).length;
      taskProgress.textContent = `${done}/${tasks.length}`;
      if (!tasks.length) {
        taskList.innerHTML = '<div class="ss-muted ss-empty-state">No tasks yet. Add one and make the session behave.</div>';
        return;
      }
      for (const task of tasks) {
        const row = document.createElement("div");
        row.className = `ss-task ${task.done ? "ss-task-done" : ""}`;
        row.innerHTML = `
          <label>
            <input type="checkbox" ${task.done ? "checked" : ""} />
            <span>${escapeHtml(task.text)}</span>
          </label>
          <button class="btn btn-ss-outline btn-sm" type="button"><i class="bi bi-trash3"></i></button>
        `;
        row.querySelector("input").addEventListener("change", (event) => {
          task.done = event.target.checked;
          saveTasks();
          renderTasks();
        });
        row.querySelector("button").addEventListener("click", () => {
          tasks = tasks.filter((item) => item.id !== task.id);
          saveTasks();
          renderTasks();
        });
        taskList.appendChild(row);
      }
    }

    function addTask(text) {
      const clean = text.trim();
      if (!clean) return;
      tasks.push({ id: Date.now() + Math.random(), text: clean, done: false });
      saveTasks();
      renderTasks();
    }

    taskForm.addEventListener("submit", (event) => {
      event.preventDefault();
      addTask(taskInput.value);
      taskInput.value = "";
      taskInput.focus();
    });

    if (clearDoneTasks) {
      clearDoneTasks.addEventListener("click", () => {
        tasks = tasks.filter((task) => !task.done);
        saveTasks();
        renderTasks();
      });
    }
    if (addRevisionTasks) {
      addRevisionTasks.addEventListener("click", () => {
        ["Review notes", "Practice weak topic", "Ask one doubt", "Summarize session"].forEach(addTask);
      });
    }

    renderTasks();
  }

  function initRoomLayout() {
    if (!roomWorkspace) return;

    const panels = Array.from(roomWorkspace.querySelectorAll(".ss-room-panel"));
    const storageKey = `studysync.room.${roomId}.layout`;
    const desktopQuery = window.matchMedia("(min-width: 992px)");
    let layout = loadLayout();
    let topZ = 10;
    let layoutLocked = localStorage.getItem(`${storageKey}.locked`) === "1";

    function loadLayout() {
      try {
        return JSON.parse(localStorage.getItem(storageKey) || "{}") || {};
      } catch {
        return {};
      }
    }

    function saveLayout() {
      if (!desktopQuery.matches) return;
      const next = {};
      for (const panel of panels) {
        const id = panel.dataset.panelId;
        next[id] = {
          x: parseFloat(panel.style.left) || 0,
          y: parseFloat(panel.style.top) || 0,
          w: parseFloat(panel.style.width) || panel.offsetWidth,
          h: parseFloat(panel.style.height) || panel.offsetHeight,
        };
      }
      localStorage.setItem(storageKey, JSON.stringify(next));
    }

    function defaultRect(panel) {
      const workspaceWidth = Math.max(1, roomWorkspace.clientWidth);
      const x = (Number(panel.dataset.defaultX || 0) / 100) * workspaceWidth;
      const y = Number(panel.dataset.defaultY || 0);
      const w = (Number(panel.dataset.defaultW || 50) / 100) * workspaceWidth;
      const h = Number(panel.dataset.defaultH || 420);
      return { x, y, w, h };
    }

    function clampRect(rect) {
      const workspaceWidth = Math.max(320, roomWorkspace.clientWidth);
      const minW = 300;
      const minH = 240;
      const x = Math.max(0, Math.min(rect.x, workspaceWidth - minW));
      const w = Math.max(minW, Math.min(rect.w, workspaceWidth - x));
      const h = Math.max(minH, rect.h);
      const y = Math.max(0, rect.y);
      return { x, y, w, h };
    }

    function applyRect(panel, rect) {
      const next = clampRect(rect);
      panel.style.left = `${next.x}px`;
      panel.style.top = `${next.y}px`;
      panel.style.width = `${next.w}px`;
      panel.style.height = `${next.h}px`;
      updateWorkspaceHeight();
    }

    function updateWorkspaceHeight() {
      if (!desktopQuery.matches) {
        roomWorkspace.style.minHeight = "";
        return;
      }
      const maxBottom = panels.reduce((bottom, panel) => {
        const y = parseFloat(panel.style.top) || 0;
        return Math.max(bottom, y + panel.offsetHeight);
      }, 0);
      roomWorkspace.style.minHeight = `${Math.max(760, maxBottom + 28)}px`;
    }

    function applyAll() {
      if (!desktopQuery.matches) {
        roomWorkspace.style.minHeight = "";
        return;
      }
      layout = loadLayout();
      for (const panel of panels) {
        const saved = layout[panel.dataset.panelId];
        applyRect(panel, saved || defaultRect(panel));
      }
    }

    function activate(panel) {
      panels.forEach((item) => item.classList.remove("ss-layout-active"));
      panel.classList.add("ss-layout-active");
      if (topZ > 90) topZ = 10;
      panel.style.zIndex = String(++topZ);
    }

    function startDrag(event, panel) {
      if (layoutLocked || !desktopQuery.matches || event.button !== 0) return;
      event.preventDefault();
      activate(panel);
      const start = {
        x: event.clientX,
        y: event.clientY,
        left: parseFloat(panel.style.left) || 0,
        top: parseFloat(panel.style.top) || 0,
      };

      const move = (moveEvent) => {
        applyRect(panel, {
          x: start.left + moveEvent.clientX - start.x,
          y: start.top + moveEvent.clientY - start.y,
          w: panel.offsetWidth,
          h: panel.offsetHeight,
        });
      };
      const up = () => {
        document.removeEventListener("pointermove", move);
        document.removeEventListener("pointerup", up);
        panel.classList.remove("ss-layout-active");
        saveLayout();
      };
      document.addEventListener("pointermove", move);
      document.addEventListener("pointerup", up);
    }

    function startResize(event, panel) {
      if (layoutLocked || !desktopQuery.matches || event.button !== 0) return;
      event.preventDefault();
      event.stopPropagation();
      activate(panel);
      const start = {
        x: event.clientX,
        y: event.clientY,
        left: parseFloat(panel.style.left) || 0,
        top: parseFloat(panel.style.top) || 0,
        w: panel.offsetWidth,
        h: panel.offsetHeight,
      };

      const move = (moveEvent) => {
        applyRect(panel, {
          x: start.left,
          y: start.top,
          w: start.w + moveEvent.clientX - start.x,
          h: start.h + moveEvent.clientY - start.y,
        });
      };
      const up = () => {
        document.removeEventListener("pointermove", move);
        document.removeEventListener("pointerup", up);
        panel.classList.remove("ss-layout-active");
        saveLayout();
        scrollChatToEnd();
      };
      document.addEventListener("pointermove", move);
      document.addEventListener("pointerup", up);
    }

    for (const panel of panels) {
      const handle = panel.querySelector(".ss-panel-drag");
      const resize = panel.querySelector(".ss-panel-resize");
      panel.addEventListener("pointerdown", () => activate(panel));
      if (handle) handle.addEventListener("pointerdown", (event) => startDrag(event, panel));
      if (resize) resize.addEventListener("pointerdown", (event) => startResize(event, panel));
    }

    if (resetRoomLayout) {
      resetRoomLayout.addEventListener("click", () => {
        localStorage.removeItem(storageKey);
        layout = {};
        for (const panel of panels) applyRect(panel, defaultRect(panel));
        scrollChatToEnd();
      });
    }

    function renderLock() {
      if (!toggleLayoutLock) return;
      document.body.classList.toggle("ss-layout-locked", layoutLocked);
      toggleLayoutLock.innerHTML = layoutLocked
        ? '<i class="bi bi-lock"></i> Layout Locked'
        : '<i class="bi bi-unlock"></i> Layout Unlocked';
    }

    if (toggleLayoutLock) {
      toggleLayoutLock.addEventListener("click", () => {
        layoutLocked = !layoutLocked;
        localStorage.setItem(`${storageKey}.locked`, layoutLocked ? "1" : "0");
        renderLock();
      });
      renderLock();
    }

    window.addEventListener("resize", () => {
      window.clearTimeout(initRoomLayout.resizeTimer);
      initRoomLayout.resizeTimer = window.setTimeout(applyAll, 120);
    });

    applyAll();
  }

  // Chat
  const chatSocket = new WebSocket(`${wsBase}/ws/rooms/${roomId}/chat/`);
  chatSend.disabled = true;
  chatSocket.onopen = () => {
    chatStatus.textContent = "Connected";
    chatSend.disabled = false;
  };
  chatSocket.onclose = () => (chatStatus.textContent = "Disconnected");
  chatSocket.onerror = () => (chatStatus.textContent = "Error");
  chatSocket.onmessage = (e) => {
    const data = JSON.parse(e.data || "{}");
    if (data.type === "chat.message") {
      appendMessage(data);
    }
  };

  function sendChat() {
    const text = (chatInput.value || "").trim();
    if (!text) return;
    if (chatSocket.readyState !== 1) {
      chatStatus.textContent = "Not connected yet";
      return;
    }
    chatSocket.send(JSON.stringify({ text }));
    chatInput.value = "";
    chatInput.focus();
  }
  chatSend.addEventListener("click", sendChat);
  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendChat();
  });

  // Notes (basic OT)
  const notesSocket = new WebSocket(`${wsBase}/ws/rooms/${roomId}/notes/`);
  let notesVersion = 0;
  let lastText = "";
  let suppressLocal = false;

  function setNotesStatus(s) {
    notesStatus.textContent = s;
  }

  notesSocket.onopen = () => setNotesStatus("Connected");
  notesSocket.onclose = () => setNotesStatus("Disconnected");
  notesSocket.onerror = () => setNotesStatus("Error");
  notesSocket.onmessage = (e) => {
    const data = JSON.parse(e.data || "{}");
    if (data.type === "notes.init") {
      notesVersion = data.version || 0;
      notesVersionEl.textContent = String(notesVersion);
      suppressLocal = true;
      notesArea.value = data.content || "";
      lastText = notesArea.value;
      suppressLocal = false;
      updateNoteStats();
      setNotesStatus("Ready");
      return;
    }
    if (data.type === "notes.applied") {
      const op = data.op || {};
      notesVersion = data.version || notesVersion;
      notesVersionEl.textContent = String(notesVersion);

      // Apply op locally (including our own echoed op)
      const cur = notesArea.value;
      const next = applyOp(cur, op);
      suppressLocal = true;
      const selStart = notesArea.selectionStart;
      const selEnd = notesArea.selectionEnd;
      notesArea.value = next;
      lastText = next;
      notesArea.selectionStart = selStart;
      notesArea.selectionEnd = selEnd;
      suppressLocal = false;
      updateNoteStats();
      return;
    }
  };

  function applyOp(content, op) {
    const type = op.op_type;
    const pos = clamp(op.pos || 0, 0, content.length);
    if (type === "insert") {
      const text = op.text || "";
      return content.slice(0, pos) + text + content.slice(pos);
    }
    if (type === "delete") {
      const length = clamp(op.length || 0, 0, content.length - pos);
      return content.slice(0, pos) + content.slice(pos + length);
    }
    return content;
  }

  function clamp(n, a, b) {
    return Math.max(a, Math.min(b, n));
  }

  function diffToOp(oldText, newText) {
    if (oldText === newText) return null;

    let prefix = 0;
    while (
      prefix < oldText.length &&
      prefix < newText.length &&
      oldText[prefix] === newText[prefix]
    ) {
      prefix++;
    }

    let oldSuffix = oldText.length - 1;
    let newSuffix = newText.length - 1;
    while (
      oldSuffix >= prefix &&
      newSuffix >= prefix &&
      oldText[oldSuffix] === newText[newSuffix]
    ) {
      oldSuffix--;
      newSuffix--;
    }

    const deleted = oldText.slice(prefix, oldSuffix + 1);
    const inserted = newText.slice(prefix, newSuffix + 1);

    if (deleted.length > 0) {
      return { op_type: "delete", pos: prefix, length: deleted.length, text: "" };
    }
    return { op_type: "insert", pos: prefix, text: inserted, length: 0 };
  }

  notesArea.addEventListener("input", () => {
    if (suppressLocal) return;
    updateNoteStats();
    const current = notesArea.value;
    const op = diffToOp(lastText, current);
    lastText = current;
    if (!op) return;
    if (notesSocket.readyState !== 1) {
      setNotesStatus("Not connected yet");
      return;
    }
    notesSocket.send(
      JSON.stringify({
        type: "notes.op",
        base_version: notesVersion,
        ...op,
      })
    );
  });

  function insertGeneratedNotes(notes) {
    if (notesSocket.readyState !== 1) {
      setNotesStatus("Not connected yet");
      return false;
    }
    const current = notesArea.value || "";
    const separator = current.trim() ? "\n\n---\n\n" : "";
    notesArea.value = `${current}${separator}${notes}`;
    notesArea.dispatchEvent(new Event("input", { bubbles: true }));
    notesArea.focus();
    notesArea.selectionStart = notesArea.value.length;
    notesArea.selectionEnd = notesArea.value.length;
    updateNoteStats();
    return true;
  }

  if (pdfNotesForm && pdfNotesInput && pdfNotesButton && pdfNotesStatus) {
    pdfNotesForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const file = pdfNotesInput.files && pdfNotesInput.files[0];
      if (!file) {
        pdfNotesStatus.textContent = "Choose a PDF first.";
        return;
      }
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        pdfNotesStatus.textContent = "Please upload a PDF file.";
        return;
      }

      const formData = new FormData(pdfNotesForm);
      pdfNotesButton.disabled = true;
      pdfNotesInput.disabled = true;
      pdfNotesStatus.textContent = "Reading PDF and generating notes...";

      try {
        const response = await fetch(pdfNotesForm.action, {
          method: "POST",
          body: formData,
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await response.json();
        if (!response.ok || !data.ok) {
          throw new Error(data.error || "Could not generate notes from this PDF.");
        }
        if (insertGeneratedNotes(data.notes || "")) {
          pdfNotesStatus.textContent = "Notes added to the shared notepad.";
          pdfNotesForm.reset();
        } else {
          pdfNotesStatus.textContent = "Notes were generated, but the shared notepad is not connected yet. Try again in a moment.";
        }
      } catch (err) {
        pdfNotesStatus.textContent = err.message || "PDF notes failed.";
      } finally {
        pdfNotesButton.disabled = false;
        pdfNotesInput.disabled = false;
      }
    });
  }

  // Pomodoro
  const pomoSocket = new WebSocket(`${wsBase}/ws/rooms/${roomId}/pomodoro/`);
  let pomoState = null;
  let localTick = null;

  function fmt(seconds) {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function renderPomo(state) {
    pomoState = state;
    pomoPhase.textContent = state.phase || "focus";
    pomoTime.textContent = fmt(state.remaining_seconds || 0);
    pomoMinutes.value = Math.max(1, Math.round((state.duration_seconds || 1500) / 60));
    pomoStatus.textContent = state.is_running ? "Running" : "Paused";
    if (localTick) clearInterval(localTick);
    if (state.is_running) {
      localTick = setInterval(() => {
        if (!pomoState || !pomoState.is_running) return;
        pomoState.remaining_seconds = Math.max(0, (pomoState.remaining_seconds || 0) - 1);
        pomoTime.textContent = fmt(pomoState.remaining_seconds);
        if (pomoState.remaining_seconds <= 0) {
          pomoStatus.textContent = "Done";
        }
      }, 1000);
    }
  }

  pomoSocket.onmessage = (e) => {
    const data = JSON.parse(e.data || "{}");
    if (data.type === "pomo.state" && data.state) {
      renderPomo(data.state);
    }
  };

  function pomoAction(action, value) {
    if (pomoSocket.readyState !== 1) {
      pomoStatus.textContent = "Not connected yet";
      return;
    }
    pomoSocket.send(JSON.stringify({ type: "pomo.action", action, value }));
  }
  pomoStart.addEventListener("click", () => pomoAction("start"));
  pomoPause.addEventListener("click", () => pomoAction("pause"));
  pomoReset.addEventListener("click", () => pomoAction("reset"));
  pomoSet.addEventListener("click", () => pomoAction("set_duration", Number(pomoMinutes.value) * 60));
  phaseFocus.addEventListener("click", () => pomoAction("switch_phase", "focus"));
  phaseBreak.addEventListener("click", () => pomoAction("switch_phase", "break"));
  document.querySelectorAll("[data-pomo-preset]").forEach((button) => {
    button.addEventListener("click", () => {
      const minutes = Number(button.dataset.pomoPreset || 25);
      pomoMinutes.value = String(minutes);
      pomoAction("set_duration", minutes * 60);
      setButtonFlash(button, "Set");
    });
  });
})();
