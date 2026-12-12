/* ============================================================
   Альма Тьютор — интерактив главной страницы
   ============================================================ */

document.addEventListener('DOMContentLoaded', function () {

    document.querySelectorAll('[data-form-target]').forEach(function (card) {
        card.addEventListener('click', function () {
            var panelId = card.getAttribute('data-form-target');
            togglePanel(panelId, true);
        });
    });

    document.querySelectorAll('[data-close-target]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var panelId = btn.getAttribute('data-close-target');
            togglePanel(panelId, false);
        });
    });

    function togglePanel(panelId, open) {
        var panel = document.getElementById(panelId);
        if (!panel) return;
        document.querySelectorAll('.form-panel').forEach(function (p) {
            p.hidden = true;
        });
        panel.hidden = !open;
        if (open) {
            panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    var hash = window.location.hash.replace('#', '');
    if (hash === 'form-tutor' || hash === 'form-student') {
        togglePanel(hash, true);
    }
});
