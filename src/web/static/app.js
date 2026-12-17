const API = "/api/v1";

const boardSelect = document.getElementById("board-select");
const boardEl = document.getElementById("board");
const toastEl = document.getElementById("toast");
const dialog = document.getElementById("board-dialog");
const boardForm = document.getElementById("board-form");

let boards = [];
let currentBoardId = null;
let toastTimer = null;

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json();
}

function toast(message) {
  toastEl.textContent = message;
  toastEl.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toastEl.hidden = true;
  }, 3000);
}

async function loadBoards() {
  boards = await api("/boards");
  boardSelect.innerHTML = "";
  for (const board of boards) {
    const option = document.createElement("option");
    option.value = board.id;
    option.textContent = board.name;
    boardSelect.append(option);
  }
  if (!boards.length) {
    currentBoardId = null;
    renderEmpty();
    return;
  }
  if (!boards.some((b) => b.id === currentBoardId)) {
    currentBoardId = boards[0].id;
  }
  boardSelect.value = currentBoardId;
  await loadBoard(currentBoardId);
}

function renderEmpty() {
  boardEl.innerHTML = `
    <div class="empty">
      <p>Досок пока нет.</p>
      <button class="btn primary" id="empty-create">Создать доску</button>
    </div>`;
  document
    .getElementById("empty-create")
    .addEventListener("click", openDialog);
}

async function loadBoard(boardId) {
  const board = await api(`/boards/${encodeURIComponent(boardId)}`);
  renderBoard(board);
}

function renderBoard(board) {
  boardEl.innerHTML = "";
  for (const column of board.columns) {
    boardEl.append(renderColumn(board, column));
  }
  boardEl.append(renderColumnForm(board));
}

function renderColumnForm(board) {
  const section = document.createElement("section");
  section.className = "column add-column";

  const form = document.createElement("form");
  form.className = "add-form";
  form.innerHTML = `
    <input name="name" maxlength="100" required
           placeholder="Новая колонка" autocomplete="off" />
    <button type="submit" title="Добавить колонку">+</button>`;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = new FormData(form).get("name").trim();
    if (!name) return;
    try {
      await api(`/boards/${board.id}/columns`, {
        method: "POST",
        body: JSON.stringify({ name }),
      });
      await loadBoard(board.id);
    } catch (error) {
      toast(error.message);
    }
  });
  section.append(form);
  return section;
}

function renderColumn(board, column) {
  const section = document.createElement("section");
  section.className = "column";
  section.dataset.columnId = column.id;

  const head = document.createElement("div");
  head.className = "column-head";
  const title = document.createElement("h2");
  title.textContent = column.name;
  const tools = document.createElement("div");
  tools.className = "column-tools";
  tools.innerHTML = `<span class="count">${column.tasks.length}</span>`;
  tools.append(columnDeleteButton(board, column));
  head.append(title, tools);
  section.append(head);

  const tasks = document.createElement("div");
  tasks.className = "tasks";
  for (const task of column.tasks) {
    tasks.append(renderTask(task));
  }
  section.append(tasks);

  const form = document.createElement("form");
  form.className = "add-form";
  form.innerHTML = `
    <input name="title" maxlength="300" required
           placeholder="Новая задача" autocomplete="off" />
    <button type="submit" title="Добавить">+</button>`;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const title = new FormData(form).get("title").trim();
    if (!title) return;
    try {
      await api(`/boards/${board.id}/tasks`, {
        method: "POST",
        body: JSON.stringify({
          column_id: column.id,
          title,
        }),
      });
      await loadBoard(board.id);
    } catch (error) {
      toast(error.message);
    }
  });
  section.append(form);

  section.addEventListener("dragover", (event) => {
    event.preventDefault();
    section.classList.add("drag-over");
  });
  section.addEventListener("dragleave", () => {
    section.classList.remove("drag-over");
  });
  section.addEventListener("drop", async (event) => {
    event.preventDefault();
    section.classList.remove("drag-over");
    const taskId = event.dataTransfer.getData("text/task-id");
    if (!taskId) return;
    try {
      await api(
        `/boards/${board.id}/tasks/${encodeURIComponent(taskId)}`,
        {
          method: "PATCH",
          body: JSON.stringify({ column_id: column.id }),
        },
      );
      await loadBoard(board.id);
    } catch (error) {
      toast(error.message);
    }
  });

  return section;
}

function columnDeleteButton(board, column) {
  const del = document.createElement("button");
  del.className = "column-delete";
  del.type = "button";
  del.title = "Удалить колонку";
  del.textContent = "✕";
  del.addEventListener("click", async () => {
    const confirmed = confirm(
      `Удалить колонку «${column.name}»?`,
    );
    if (!confirmed) return;
    try {
      await api(
        `/boards/${board.id}/columns/${column.id}`,
        { method: "DELETE" },
      );
      await loadBoard(board.id);
    } catch (error) {
      toast(error.message);
    }
  });
  return del;
}

function renderTask(task) {
  const card = document.createElement("article");
  card.className = "task";
  card.draggable = true;
  card.dataset.taskId = task.id;

  const title = document.createElement("p");
  title.className = "task-title";
  title.textContent = task.title;
  card.append(title);

  if (task.description) {
    const desc = document.createElement("p");
    desc.className = "task-desc";
    desc.textContent = task.description;
    card.append(desc);
  }

  const del = document.createElement("button");
  del.className = "task-delete";
  del.type = "button";
  del.title = "Удалить";
  del.textContent = "✕";
  del.addEventListener("click", async () => {
    try {
      await api(
        `/boards/${currentBoardId}/tasks/${encodeURIComponent(task.id)}`,
        { method: "DELETE" },
      );
      await loadBoard(currentBoardId);
    } catch (error) {
      toast(error.message);
    }
  });
  card.append(del);

  card.addEventListener("dragstart", (event) => {
    event.dataTransfer.setData("text/task-id", task.id);
    event.dataTransfer.effectAllowed = "move";
    requestAnimationFrame(() => card.classList.add("dragging"));
  });
  card.addEventListener("dragend", () => {
    card.classList.remove("dragging");
  });

  return card;
}

function openDialog() {
  boardForm.reset();
  dialog.showModal();
}

document
  .getElementById("new-board-btn")
  .addEventListener("click", openDialog);

document.getElementById("board-cancel").addEventListener("click", () => {
  dialog.close();
});

boardForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(boardForm);
  const name = data.get("name").trim();
  if (!name) return;
  const columns = data
    .get("columns")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean)
    .map((columnName, index) => ({ id: index + 1, name: columnName }));
  try {
    const board = await api("/boards", {
      method: "POST",
      body: JSON.stringify({
        name,
        columns: columns.length ? columns : null,
      }),
    });
    dialog.close();
    currentBoardId = board.id;
    await loadBoards();
    toast(`Доска «${board.name}» создана`);
  } catch (error) {
    toast(error.message);
  }
});

boardSelect.addEventListener("change", async () => {
  currentBoardId = boardSelect.value;
  try {
    await loadBoard(currentBoardId);
  } catch (error) {
    toast(error.message);
  }
});

// --- live updates: server-sent events ---

let refreshTimer = null;

function scheduleRefresh(reloadBoardList) {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => {
    const run = reloadBoardList
      ? loadBoards
      : () => loadBoard(currentBoardId);
    run().catch((error) => toast(error.message));
  }, 50);
}

const eventStream = new EventSource(`${API}/events`);

eventStream.onmessage = (message) => {
  let event;
  try {
    event = JSON.parse(message.data);
  } catch {
    return;
  }
  const payload = event.payload || {};
  if (event.kind === "kanban.board.created") {
    scheduleRefresh(true);
  } else if (payload.board_id === currentBoardId) {
    scheduleRefresh(false);
  }
};

eventStream.onerror = () => {
  // EventSource reconnects on its own.
};

loadBoards().catch((error) => toast(error.message));
