const search = document.querySelector("#search");
const total = document.querySelector("#total");
const list = document.querySelector("#tasks");
const empty = document.querySelector("#empty");
const listError = document.querySelector("#list-error");
const retry = document.querySelector("#retry");
const newTask = document.querySelector("#new-task");
const editor = document.querySelector("#editor");
const form = document.querySelector("#task-form");
const saveError = document.querySelector("#save-error");
const deleteDialog = document.querySelector("#delete-dialog");
const deleteError = document.querySelector("#delete-error");
const confirmDelete = document.querySelector("#confirm-delete");
const dateFormat = new Intl.DateTimeFormat("en-US", {dateStyle: "medium", timeZone: "UTC"});

let listRequest = 0;
let editingId;
let deletingId;

async function api(path = "", method = "GET", data) {
  let response;
  try {
    response = await fetch("/api/tasks" + path, {
      method,
      headers: data === undefined ? {} : {"Content-Type": "application/json"},
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch {
    throw new Error("Cannot reach the server. Check that Flask is running, then try again.");
  }
  if (response.status === 204) return;
  const result = await response.json().catch(() => null);
  if (!response.ok || result === null) {
    throw new Error(result?.error ?? "The server could not complete the request. Try again.");
  }
  return result;
}

function showError(element, message = "") {
  element.textContent = message;
  element.hidden = !message;
}

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function action(label, task, callback) {
  const button = element("button", label);
  button.type = "button";
  button.setAttribute("aria-label", label + " " + task.title);
  button.addEventListener("click", () => callback(task));
  return button;
}

function taskRow(task) {
  const row = element("li", "", "row");
  const details = element("div", "", "details");
  details.append(element("strong", task.title, "task-title"), element("p", task.description, "description"));
  const badge = element("span", task.status, "badge " + task.status.toLowerCase().replaceAll(" ", "-"));
  const due = element("time", dateFormat.format(new Date(task.due_date + "T00:00:00Z")));
  due.dateTime = task.due_date;
  const buttons = element("div", "", "actions");
  buttons.append(action("Edit", task, openEditor), action("Delete", task, openDelete));
  row.append(details, badge, due, buttons);
  return row;
}

async function loadTasks() {
  const requestId = ++listRequest;
  const query = search.value.trim();
  showError(listError);
  retry.hidden = true;
  try {
    const result = await api("?" + new URLSearchParams({q: query}));
    if (requestId !== listRequest) return;
    total.textContent = result.total;
    list.replaceChildren(...result.tasks.map(taskRow));
    empty.hidden = result.tasks.length > 0;
    empty.textContent = query ? "No tasks match your search." : "No tasks yet. Select New task to get started.";
  } catch (error) {
    if (requestId !== listRequest) return;
    list.replaceChildren();
    total.textContent = "—";
    empty.hidden = true;
    showError(listError, error.message);
    retry.hidden = false;
  }
}

function openEditor(task) {
  form.reset();
  showError(saveError);
  editingId = task?.id;
  document.querySelector("#editor-title").textContent = task ? "Edit task" : "New task";
  if (task) {
    for (const field of ["title", "description", "due_date", "status"]) {
      form.elements.namedItem(field).value = task[field];
    }
  }
  editor.showModal();
}

function openDelete(task) {
  deletingId = task.id;
  showError(deleteError);
  document.querySelector("#delete-message").textContent = "Delete “" + task.title + "” from the task list?";
  deleteDialog.showModal();
}

async function saveChange(dialog, errorBox, operation) {
  const controls = [...dialog.querySelectorAll("button")];
  controls.forEach(control => { control.disabled = true; });
  showError(errorBox);
  try {
    await operation();
    dialog.close();
    await loadTasks();
    newTask.focus();
  } catch (error) {
    showError(errorBox, error.message);
  } finally {
    controls.forEach(control => { control.disabled = false; });
  }
}

for (const dialog of [editor, deleteDialog]) {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", event => {
    if (dialog.querySelector("button:disabled")) event.preventDefault();
  });
}
newTask.addEventListener("click", () => openEditor());
search.addEventListener("input", loadTasks);
retry.addEventListener("click", loadTasks);

form.addEventListener("submit", event => {
  event.preventDefault();
  if (form.querySelector("button:disabled")) return;
  const task = Object.fromEntries(new FormData(form));
  const operation = editingId === undefined
    ? () => api("", "POST", task)
    : () => api("/" + editingId, "PUT", task);
  saveChange(editor, saveError, operation);
});

confirmDelete.addEventListener("click", () => {
  saveChange(deleteDialog, deleteError, () => api("/" + deletingId, "DELETE"));
});

loadTasks();
