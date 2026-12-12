/* Личный кабинет — загрузка и сохранение профиля */
(function () {
    var cabinet = document.getElementById('cabinet');
    var notLogged = document.getElementById('not-logged');
    var msg = document.getElementById('msg');
    var roleNames = { student: 'Студент', tutor: 'Репетитор' };

    function showMsg(text, type) {
        if (!msg) return;
        msg.textContent = text;
        msg.className = 'msg msg--' + (type || 'error');
    }

    function fill(user) {
        document.getElementById('user-name').textContent = user.name;
        document.getElementById('user-email').textContent = user.email;
        var badge = document.getElementById('user-role');
        badge.textContent = roleNames[user.role] || user.role;
        badge.className = 'badge badge--' + user.role;
        var p = user.profile || {};
        document.getElementById('subject').value = p.subject || '';
        document.getElementById('grade_level').value = p.grade_level || '';
        document.getElementById('hourly_rate').value = p.hourly_rate || '';
        document.getElementById('contacts').value = p.contacts || '';
        document.getElementById('bio').value = p.bio || '';
    }

    fetch('/api/me', { credentials: 'same-origin' })
        .then(function (r) {
            if (r.status === 401) { throw new Error('not_auth'); }
            return r.json();
        })
        .then(function (data) {
            cabinet.hidden = false;
            notLogged.hidden = true;
            fill(data.user);
        })
        .catch(function () {
            cabinet.hidden = true;
            notLogged.hidden = false;
        });

    var form = document.getElementById('profile-form');
    form.addEventListener('submit', function (e) {
        e.preventDefault();
        fetch('/api/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({
                subject: form.subject.value,
                grade_level: form.grade_level.value,
                hourly_rate: form.hourly_rate.value,
                contacts: form.contacts.value,
                bio: form.bio.value
            })
        }).then(function (r) {
            if (r.ok) { showMsg('Сохранено.', 'ok'); }
            else { showMsg('Не удалось сохранить.'); }
        }).catch(function () { showMsg('Сервер недоступен.'); });
    });

    var logout = document.getElementById('logout-link');
    if (logout) {
        logout.addEventListener('click', function (e) {
            e.preventDefault();
            fetch('/api/logout', { method: 'POST', credentials: 'same-origin' })
                .finally(function () { window.location.href = 'index.html'; });
        });
    }
})();
