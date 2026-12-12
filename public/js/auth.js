/* Регистрация и вход — /api/register и /api/login */
(function () {
    var msg = document.getElementById('msg');

    function showMsg(text, type) {
        if (!msg) return;
        msg.textContent = text;
        msg.className = 'msg msg--' + (type || 'error');
    }

    function postJSON(url, data) {
        return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify(data)
        }).then(function (r) {
            return r.json().catch(function () { return {}; }).then(function (body) {
                return { ok: r.ok, status: r.status, body: body };
            });
        });
    }

    var errors = {
        invalid_email: 'Некорректный e-mail.',
        password_too_short: 'Пароль должен быть не короче 6 символов.',
        invalid_name: 'Укажите имя.',
        invalid_role: 'Неверная роль.',
        email_taken: 'Этот e-mail уже зарегистрирован.',
        invalid_credentials: 'Неверный e-mail или пароль.'
    };

    var regForm = document.getElementById('register-form');
    if (regForm) {
        regForm.addEventListener('submit', function (e) {
            e.preventDefault();
            var role = (regForm.querySelector('input[name="role"]:checked') || {}).value || 'student';
            postJSON('/api/register', {
                name: regForm.name.value.trim(),
                email: regForm.email.value.trim(),
                password: regForm.password.value,
                role: role
            }).then(function (res) {
                if (res.ok) { window.location.href = 'cabinet.html'; }
                else { showMsg(errors[res.body.error] || 'Ошибка регистрации.'); }
            }).catch(function () { showMsg('Сервер недоступен.'); });
        });
    }

    var loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', function (e) {
            e.preventDefault();
            postJSON('/api/login', {
                email: loginForm.email.value.trim(),
                password: loginForm.password.value
            }).then(function (res) {
                if (res.ok) { window.location.href = 'cabinet.html'; }
                else { showMsg(errors[res.body.error] || 'Не удалось войти.'); }
            }).catch(function () { showMsg('Сервер недоступен.'); });
        });
    }
})();
