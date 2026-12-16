document.getElementById('year').textContent = new Date().getFullYear();
const toast = document.getElementById('toast');
document.querySelectorAll('[data-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      toast.classList.add('show');
      window.setTimeout(() => toast.classList.remove('show'), 1700);
    } catch {
      button.textContent = button.dataset.copy;
    }
  });
});
