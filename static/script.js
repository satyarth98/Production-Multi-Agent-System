const form = document.getElementById('support-form');
const question = document.getElementById('question');
const samples = form.querySelector('.samples');
const submit = form.querySelector('.submit');
const ready = submit.querySelector('.submit-ready');
const pending = submit.querySelector('.submit-pending');
const status = document.getElementById('response-status');
const placeholder = document.getElementById('response-placeholder');

samples.hidden = false;
for (const button of samples.querySelectorAll('[data-question]')) {
    button.addEventListener('click', () => {
        question.value = button.dataset.question;
        question.setCustomValidity('');
        question.focus();
    });
}

form.addEventListener('submit', (event) => {
    if (!question.value.trim()) {
        event.preventDefault();
        question.setCustomValidity('Enter a question to continue.');
        question.reportValidity();
        return;
    }

    submit.disabled = true;
    ready.hidden = true;
    pending.hidden = false;
    if (placeholder) placeholder.hidden = true;
    status.textContent = 'Processing your question…';
});

question.addEventListener('input', () => question.setCustomValidity(''));
window.addEventListener('pageshow', () => {
    submit.disabled = false;
    ready.hidden = false;
    pending.hidden = true;
    if (placeholder) placeholder.hidden = false;
    status.textContent = '';
});
