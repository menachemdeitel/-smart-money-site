import os
from flask import (Blueprint, Flask, render_template, request, redirect, url_for, session, flash, current_app, send_file, jsonify)
from models import create_user, authenticate_user, get_conn, set_totp_secret, get_user_by_id, get_user_by_username
from advisor import score_investments, advisor_suggestion
from email_utils import send_email
from datetime import datetime
import io
import matplotlib.pyplot as plt
import pyotp
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

def register_routes(app: Flask):
    bp = Blueprint('main', __name__)

    def tmpl(name):
        lang = app.config.get('APP_LANG', 'en')
        return f"{lang}/{name}"

    def get_serializer():
        return URLSafeTimedSerializer(app.config.get('SECRET_KEY', 'dev-secret-key'))

    @bp.route('/')
    def index():
        user = session.get('user')
        return render_template(tmpl('dashboard.html'), user=user)

    @bp.route('/register', methods=['GET','POST'])
    def register():
        if request.method == 'POST':
            username = request.form['username']
            email = request.form['email']
            password = request.form['password']
            try:
                uid = create_user(app.config['DATABASE'], username, email, password)
                send_email(email, 'Welcome!', f'Hello {username}, welcome!')
                flash('Registered successfully. Please log in.')
                return redirect(url_for('main.login'))
            except Exception as e:
                flash('Registration failed: ' + str(e))
        return render_template(tmpl('register.html'))

    @bp.route('/login', methods=['GET','POST'])
    def login():
        if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']
            user = authenticate_user(app.config['DATABASE'], username, password)
            if user:
                # if 2FA enabled, require code
                if user.get('is_2fa_enabled'):
                    session['pre_2fa_user'] = {'id': user['id'], 'username': user['username'], 'email': user['email']}
                    return redirect(url_for('main.verify_2fa'))
                session['user'] = {'id': user['id'], 'username': user['username'], 'email': user['email']}
                flash('Logged in')
                return redirect(url_for('main.index'))
            flash('Invalid credentials')
        return render_template(tmpl('login.html'))

    @bp.route('/verify-2fa', methods=['GET','POST'])
    def verify_2fa():
        pre = session.get('pre_2fa_user')
        if not pre:
            return redirect(url_for('main.login'))
        user = get_user_by_id(app.config['DATABASE'], pre['id'])
        if request.method == 'POST':
            code = request.form.get('code','')
            totp = pyotp.TOTP(user.get('totp_secret'))
            if totp.verify(code):
                session['user'] = {'id': user['id'], 'username': user['username'], 'email': user['email']}
                session.pop('pre_2fa_user', None)
                flash('2FA verified, logged in')
                return redirect(url_for('main.index'))
            flash('Invalid 2FA code')
        return render_template(tmpl('verify_2fa.html'))

    @bp.route('/logout')
    def logout():
        session.pop('user', None)
        flash('Logged out')
        return redirect(url_for('main.index'))

    @bp.route('/budget', methods=['GET','POST'])
    def budget():
        user = session.get('user')
        if not user:
            flash('Please log in')
            return redirect(url_for('main.login'))
        conn = get_conn(app.config['DATABASE'])
        cur = conn.cursor()
        if request.method == 'POST':
            name = request.form['name']
            amount = float(request.form['amount'])
            cur.execute('INSERT INTO budgets (user_id, name, amount, created_at) VALUES (?,?,?,?)',
                        (user['id'], name, amount, datetime.utcnow().isoformat()))
            conn.commit()
            flash('Budget saved')
        cur.execute('SELECT * FROM budgets WHERE user_id = ?', (user['id'],))
        budgets = cur.fetchall()
        conn.close()
        return render_template(tmpl('budget.html'), budgets=budgets, user=user)

    @bp.route('/advisor')
    def advisor():
        user = session.get('user')
        suggestions = advisor_suggestion()
        return render_template(tmpl('advisor.html'), suggestions=suggestions, user=user)

    @bp.route('/game', methods=['GET','POST'])
    def game():
        user = session.get('user')
        investments = [
            {'id': 1, 'name': 'Alpha Fund', 'risk': 3},
            {'id': 2, 'name': 'Beta Co', 'risk': 5},
            {'id': 3, 'name': 'Gamma ETF', 'risk': 2},
        ]
        ranked = score_investments(investments)
        if request.method == 'POST' and user:
            conn = get_conn(app.config['DATABASE'])
            cur = conn.cursor()
            cur.execute('INSERT INTO scores (user_id, score, reason, created_at) VALUES (?,?,?,?)',
                        (user['id'], int(request.form.get('score', 0)), request.form.get('reason', ''), datetime.utcnow().isoformat()))
            conn.commit()
            conn.close()
            flash('Score saved')
            return redirect(url_for('main.game'))
        return render_template(tmpl('investment_game.html'), investments=investments, ranked=ranked, user=user)

    @bp.route('/send-test-email')
    def send_test_email():
        user = session.get('user')
        target = user['email'] if user else os.environ.get('SMTP_USER', 'test@example.com')
        send_email(target, 'Test email', 'This is a test (placeholder).')
        flash('Sent (placeholder or real if configured)')
        return redirect(url_for('main.index'))

    # ---------- Password reset ----------
    @bp.route('/reset-request', methods=['GET','POST'])
    def reset_request():
        if request.method == 'POST':
            email = request.form.get('email')
            # find user
            # generate token and send email with link
            conn = get_conn(app.config['DATABASE'])
            cur = conn.cursor()
            cur.execute('SELECT * FROM users WHERE email = ?', (email,))
            row = cur.fetchone()
            conn.close()
            if row:
                s = get_serializer()
                token = s.dumps({'id': row['id'], 'email': row['email']})
                reset_link = url_for('main.reset_token', token=token, _external=True)
                send_email(row['email'], 'Password reset', f'Click to reset: {reset_link}')
            flash('If the email exists, a reset link was sent.')
            return redirect(url_for('main.index'))
        return render_template(tmpl('reset_request.html'))

    @bp.route('/reset/<token>', methods=['GET','POST'])
    def reset_token(token):
        s = get_serializer()
        try:
            data = s.loads(token, max_age=3600)
        except (SignatureExpired, BadSignature):
            flash('Invalid or expired token')
            return redirect(url_for('main.index'))
        if request.method == 'POST':
            newpw = request.form.get('password')
            conn = get_conn(app.config['DATABASE'])
            cur = conn.cursor()
            from werkzeug.security import generate_password_hash
            cur.execute('UPDATE users SET password_hash = ? WHERE id = ?', (generate_password_hash(newpw), data['id']))
            conn.commit()
            conn.close()
            flash('Password reset. Please login.')
            return redirect(url_for('main.login'))
        return render_template(tmpl('reset_form.html'))

    # --------- 2FA setup ----------
    @bp.route('/2fa-setup', methods=['GET','POST'])
    def twofa_setup():
        user = session.get('user')
        if not user:
            flash('Login first')
            return redirect(url_for('main.login'))
        # generate secret and show QR friendly string
        secret = pyotp.random_base32()
        if request.method == 'POST':
            # save secret for user
            set_totp_secret(app.config['DATABASE'], user['id'], secret)
            flash('2FA enabled')
            return redirect(url_for('main.index'))
        uri = pyotp.totp.TOTP(secret).provisioning_uri(name=user['email'], issuer_name='FlaskDemo')
        return render_template(tmpl('2fa_setup.html'), secret=secret, uri=uri, user=user)

    # --------- Stats route (matplotlib) ----------
    @bp.route('/stats.png')
    def stats_png():
        user = session.get('user')
        conn = get_conn(app.config['DATABASE'])
        cur = conn.cursor()
        if user:
            cur.execute('SELECT name, amount FROM budgets WHERE user_id = ?', (user['id'],))
        else:
            cur.execute('SELECT name, amount FROM budgets')
        rows = cur.fetchall()
        conn.close()
        labels = [r['name'] for r in rows] or ['empty']
        amounts = [r['amount'] for r in rows] or [0]
        fig, ax = plt.subplots()
        ax.bar(labels, amounts)
        ax.set_title('Budgets')
        buf = io.BytesIO()
        fig.savefig(buf, format='png')
        plt.close(fig)
        buf.seek(0)
        return send_file(buf, mimetype='image/png')

    # --------- Simple JSON API ----------
    @bp.route('/api/budgets')
    def api_budgets():
        user = session.get('user')
        conn = get_conn(app.config['DATABASE'])
        cur = conn.cursor()
        if user:
            cur.execute('SELECT id, name, amount FROM budgets WHERE user_id = ?', (user['id'],))
        else:
            cur.execute('SELECT id, name, amount FROM budgets')
        rows = cur.fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    @bp.route('/api/scores')
    def api_scores():
        user = session.get('user')
        conn = get_conn(app.config['DATABASE'])
        cur = conn.cursor()
        if user:
            cur.execute('SELECT id, score, reason, created_at FROM scores WHERE user_id = ?', (user['id'],))
        else:
            cur.execute('SELECT id, score, reason, created_at FROM scores')
        rows = cur.fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    app.register_blueprint(bp)
