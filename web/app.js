const form = document.querySelector('#add-form');
const titleInput = document.querySelector('#title');
const addButton = form.querySelector('button');
const refreshButton = document.querySelector('#refresh');
const message = document.querySelector('#message');
const empty = document.querySelector('#empty');
const list = document.querySelector('#tasks');
const demoNotice = document.querySelector('#demo');

let tasks = [];
let loaded = false;
let busy = false;

function announce(text, error = false) {
  message.textContent = text;
  message.classList.toggle('error', error);
}

function setBusy(value) {
  busy = value;
  titleInput.disabled = !loaded;
  titleInput.readOnly = busy;
  addButton.disabled = !loaded || busy;
  refreshButton.disabled = busy;
  for (const button of list.querySelectorAll('button')) {
    button.disabled = busy;
  }
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error('Could not reach the todo app. Try again.');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error(data?.error || 'Something went wrong. Try again.');
  }
  return data;
}

function actionButton(label, task, action) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = `secondary ${action}`;
  button.textContent = label;
  button.setAttribute('aria-label', `${label}: ${task.title}`);
  button.addEventListener('click', () => updateTask(task, action, button));
  return button;
}

function render() {
  empty.hidden = !loaded || tasks.length > 0;
  list.replaceChildren();
  for (const task of tasks) {
    const row = document.createElement('li');
    row.className = 'task';
    const text = document.createElement('div');
    text.className = 'task-text';
    const title = document.createElement('p');
    title.className = 'task-title';
    title.textContent = task.title;
    const status = document.createElement('p');
    status.className = 'task-status';
    status.textContent = task.completed ? 'Completed' : 'Pending';
    text.append(title, status);

    const actions = document.createElement('div');
    actions.className = 'actions';
    if (!task.completed) actions.append(actionButton('Complete', task, 'complete'));
    actions.append(actionButton('Delete', task, 'delete'));
    row.append(text, actions);
    list.append(row);
  }
}

async function refresh() {
  if (busy) return;
  setBusy(true);
  announce('Loading tasks…');
  try {
    const data = await request('/api/tasks');
    tasks = data.tasks;
    loaded = true;
    demoNotice.hidden = !data.demo;
    render();
    announce('Tasks up to date.');
  } catch (error) {
    announce(error.message, true);
  } finally {
    setBusy(false);
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (busy || !loaded) return;
  const title = titleInput.value.trim();
  if (!title) {
    titleInput.setAttribute('aria-invalid', 'true');
    announce('Enter a task title.', true);
    titleInput.focus();
    return;
  }
  setBusy(true);
  announce('Adding task…');
  try {
    const task = await request('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    tasks.push(task);
    titleInput.value = '';
    render();
    announce('Task added.');
  } catch (error) {
    announce(error.message, true);
  } finally {
    setBusy(false);
    titleInput.focus();
  }
});

async function updateTask(task, action, button) {
  if (busy) return;
  const removing = action === 'delete';
  const position = tasks.indexOf(task);
  let focus = button;
  setBusy(true);
  announce(removing ? 'Deleting task…' : 'Completing task…');
  try {
    const updated = await request(`/api/tasks/${task.id}`, {
      method: removing ? 'DELETE' : 'PATCH',
    });
    if (removing) {
      tasks.splice(position, 1);
    } else {
      tasks[position] = updated;
    }
    render();
    const nextRow = list.children[Math.min(position, list.children.length - 1)];
    focus = nextRow?.querySelector('button') || titleInput;
    announce(removing ? 'Task deleted.' : 'Task completed.');
  } catch (error) {
    announce(error.message, true);
  } finally {
    setBusy(false);
    focus.focus();
  }
}

titleInput.addEventListener('input', () => titleInput.removeAttribute('aria-invalid'));
refreshButton.addEventListener('click', async () => {
  await refresh();
  refreshButton.focus();
});
refresh();
