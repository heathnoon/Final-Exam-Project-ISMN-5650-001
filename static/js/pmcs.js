const form = document.getElementById('pmcs-form');
if (form) {
  const items = [...form.querySelectorAll('.pmcs-item')];
  function refresh() {
    let done = 0, failed = 0;
    items.forEach(item => {
      const result = item.querySelector('input[type=radio]:checked');
      const fault = item.querySelector('input[type=checkbox]');
      const note = item.querySelector('textarea');
      if (result) done++;
      if (result?.value === 'Fail') failed++;
      note.required = result?.value === 'Fail' || fault.checked;
    });
    document.getElementById('pmcs-count').textContent = `${done} / ${items.length}`;
    document.getElementById('pmcs-failed').textContent = failed;
    document.getElementById('pmcs-progress').value = done;
  }
  form.addEventListener('change', refresh);
  refresh();
}
