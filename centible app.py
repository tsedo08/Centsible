import math
from urllib.parse import quote
import os
import sqlite3
import datetime as dt
from functools import wraps
from zoneinfo import ZoneInfo, available_timezones

from flask import Flask, g, flash, redirect, render_template_string, request, session, url_for, abort
from jinja2 import DictLoader
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.environ.get("DB_PATH", "finance.db")
CURRENCIES = ["KRW", "MNT"]
CATEGORIES = ["Food", "Transport", "Housing", "Tuition/School", "Phone/Internet",
              "Shopping", "Health", "Entertainment", "Transfer", "Salary/Allowance", "Other"]
TIMEZONES = sorted(z for z in available_timezones() if "/" in z)

LANGS = {"en": "English", "mn": "Монгол", "ko": "한국어", "zh": "中文", "es": "Español", "fr": "Français"}
LANG_ORDER = ["en", "mn", "ko", "zh", "es", "fr"]

# key: (English, Mongolian, Korean, Chinese, Spanish, French)
STRINGS = {
    "app": ("Centsible", "Centsible", "Centsible", "Centsible", "Centsible", "Centsible"),
    "tips": ("Tips & Quotes", "Зөвлөгөө ба ишлэл", "팁과 명언", "理财建议与名言", "Consejos y citas", "Conseils et citations"),
    "pie_title": ("Spending breakdown", "Зарлагын задаргаа", "지출 구성", "支出构成", "Desglose de gastos", "Répartition des dépenses"),
    "dashboard": ("Dashboard", "Хяналтын самбар", "대시보드", "仪表板", "Panel", "Tableau de bord"),
    "settings": ("Settings", "Тохиргоо", "설정", "设置", "Configuración", "Paramètres"),
    "logout": ("Log out", "Гарах", "로그아웃", "退出", "Cerrar sesión", "Se déconnecter"),
    "signup": ("Sign up", "Бүртгүүлэх", "회원가입", "注册", "Registrarse", "S'inscrire"),
    "login": ("Log in", "Нэвтрэх", "로그인", "登录", "Iniciar sesión", "Se connecter"),
    "create_account": ("Create account", "Бүртгэл үүсгэх", "계정 만들기", "创建账户", "Crear cuenta", "Créer un compte"),
    "email": ("Email", "Имэйл", "이메일", "邮箱", "Correo electrónico", "E-mail"),
    "password_hint": ("Password (8+ characters)", "Нууц үг (8+ тэмдэгт)", "비밀번호 (8자 이상)", "密码（至少8个字符）", "Contraseña (8 o más caracteres)", "Mot de passe (8 caractères minimum)"),
    "have_account": ("Already have an account? Log in", "Бүртгэлтэй юу? Нэвтрэх", "이미 계정이 있나요? 로그인", "已有账户？登录", "¿Ya tienes cuenta? Inicia sesión", "Vous avez déjà un compte ? Connectez-vous"),
    "no_account": ("No account yet? Sign up", "Бүртгэлгүй юу? Бүртгүүлэх", "계정이 없나요? 회원가입", "还没有账户？注册", "¿No tienes cuenta? Regístrate", "Pas encore de compte ? Inscrivez-vous"),
    "month": ("Month", "Сар", "월", "月份", "Mes", "Mois"),
    "show": ("Show", "Харах", "보기", "查看", "Mostrar", "Afficher"),
    "totals_for": ("Totals for", "Нийт дүн", "합계", "汇总", "Totales de", "Totaux pour"),
    "currency": ("Currency", "Валют", "통화", "货币", "Moneda", "Devise"),
    "income": ("Income", "Орлого", "수입", "收入", "Ingresos", "Revenus"),
    "expenses": ("Expenses", "Зарлага", "지출", "支出", "Gastos", "Dépenses"),
    "net": ("Net", "Цэвэр", "순액", "净额", "Neto", "Net"),
    "spending_by_category": ("Spending by category", "Ангилалаар зарлага", "카테고리별 지출", "分类支出", "Gasto por categoría", "Dépenses par catégorie"),
    "no_expenses": ("No expenses this month.", "Энэ сард зарлага байхгүй.", "이번 달 지출이 없습니다.", "本月没有支出。", "No hay gastos este mes.", "Aucune dépense ce mois-ci."),
    "budgets": ("Budgets", "Төсөв", "예산", "预算", "Presupuestos", "Budgets"),
    "over_budget": ("Over budget", "Төсвөөс хэтэрсэн", "예산 초과", "超出预算", "Presupuesto superado", "Budget dépassé"),
    "almost_limit": ("Almost at limit", "Хязгаарт ойртсон", "한도에 근접", "接近上限", "Cerca del límite", "Proche de la limite"),
    "of": ("of", "-с", "/", "/", "de", "sur"),
    "no_budgets": ("No budgets set for this month.", "Энэ сард төсөв тохируулаагүй.", "이번 달 예산이 없습니다.", "本月未设置预算。", "No hay presupuestos para este mes.", "Aucun budget défini pour ce mois-ci."),
    "category": ("Category", "Ангилал", "카테고리", "分类", "Categoría", "Catégorie"),
    "monthly_limit": ("Monthly limit", "Сарын хязгаар", "월 한도", "月度上限", "Límite mensual", "Limite mensuelle"),
    "save_budget": ("Save budget", "Төсөв хадгалах", "예산 저장", "保存预算", "Guardar presupuesto", "Enregistrer le budget"),
    "add_transaction": ("Add transaction", "Гүйлгээ нэмэх", "거래 추가", "添加交易", "Añadir transacción", "Ajouter une transaction"),
    "date": ("Date", "Огноо", "날짜", "日期", "Fecha", "Date"),
    "type": ("Type", "Төрөл", "유형", "类型", "Tipo", "Type"),
    "expense": ("Expense", "Зарлага", "지출", "支出", "Gasto", "Dépense"),
    "amount": ("Amount", "Дүн", "금액", "金额", "Importe", "Montant"),
    "note": ("Note", "Тэмдэглэл", "메모", "备注", "Nota", "Note"),
    "add": ("Add", "Нэмэх", "추가", "添加", "Añadir", "Ajouter"),
    "transactions": ("Transactions", "Гүйлгээнүүд", "거래 내역", "交易记录", "Transacciones", "Transactions"),
    "added": ("Added", "Нэмсэн", "등록 시간", "添加时间", "Añadido", "Ajouté le"),
    "delete": ("Delete", "Устгах", "삭제", "删除", "Eliminar", "Supprimer"),
    "no_transactions": ("No transactions this month.", "Энэ сард гүйлгээ байхгүй.", "이번 달 거래가 없습니다.", "本月没有交易。", "No hay transacciones este mes.", "Aucune transaction ce mois-ci."),
    "transfers_title": ("Transfers: MNT to KRW", "Шилжүүлэг: MNT → KRW", "송금: MNT → KRW", "转账：MNT → KRW", "Transferencias: MNT a KRW", "Transferts : MNT vers KRW"),
    "sent": ("Sent", "Илгээсэн", "보낸 금액", "转出", "Enviado", "Envoyé"),
    "rate": ("Rate (KRW per 1 MNT)", "Ханш (KRW / 1 MNT)", "환율 (KRW / 1 MNT)", "汇率（每1 MNT兑换KRW）", "Tipo de cambio (KRW por 1 MNT)", "Taux (KRW pour 1 MNT)"),
    "krw_received": ("KRW received", "Хүлээн авсан KRW", "받은 KRW", "收到的KRW", "KRW recibidos", "KRW reçus"),
    "log_transfer": ("Log transfer", "Шилжүүлэг бүртгэх", "송금 기록", "记录转账", "Registrar transferencia", "Enregistrer le transfert"),
    "no_transfers": ("No transfers this month.", "Энэ сард шилжүүлэг байхгүй.", "이번 달 송금이 없습니다.", "本月没有转账。", "No hay transferencias este mes.", "Aucun transfert ce mois-ci."),
    "amount_sent_mnt": ("Amount sent (MNT)", "Илгээсэн дүн (MNT)", "보낸 금액 (MNT)", "转出金额（MNT）", "Monto enviado (MNT)", "Montant envoyé (MNT)"),
    "time_zone": ("Time zone", "Цагийн бүс", "시간대", "时区", "Zona horaria", "Fuseau horaire"),
    "current_time": ("Current time in your zone", "Таны цагийн бүсийн одоогийн цаг", "현재 시간", "您所在时区的当前时间", "Hora actual en tu zona", "Heure actuelle dans votre fuseau"),
    "save": ("Save", "Хадгалах", "저장", "保存", "Guardar", "Enregistrer"),
    "tz_updated": ("Time zone updated.", "Цагийн бүс шинэчлэгдлээ.", "시간대가 변경되었습니다.", "时区已更新。", "Zona horaria actualizada.", "Fuseau horaire mis à jour."),
    "tz_unknown": ("Unknown time zone.", "Тодорхойгүй цагийн бүс.", "알 수 없는 시간대입니다.", "未知时区。", "Zona horaria desconocida.", "Fuseau horaire inconnu."),
    "err_signup": ("Enter a valid email and a password of 8+ characters.", "Зөв имэйл, 8+ тэмдэгттэй нууц үг оруулна уу.", "올바른 이메일과 8자 이상의 비밀번호를 입력하세요.", "请输入有效邮箱和至少8个字符的密码。", "Introduce un correo válido y una contraseña de 8 o más caracteres.", "Saisissez un e-mail valide et un mot de passe d'au moins 8 caractères."),
    "err_email_taken": ("That email is already registered.", "Энэ имэйл бүртгэлтэй байна.", "이미 등록된 이메일입니다.", "该邮箱已注册。", "Ese correo ya está registrado.", "Cet e-mail est déjà enregistré."),
    "err_login": ("Wrong email or password.", "Имэйл эсвэл нууц үг буруу байна.", "이메일 또는 비밀번호가 올바르지 않습니다.", "邮箱或密码错误。", "Correo o contraseña incorrectos.", "E-mail ou mot de passe incorrect."),
    "err_tx": ("Check the date, amount, and choices and try again.", "Огноо, дүн, сонголтоо шалгаад дахин оролдоно уу.", "날짜, 금액, 선택 항목을 확인하고 다시 시도하세요.", "请检查日期、金额和选项后重试。", "Revisa la fecha, el importe y las opciones e inténtalo de nuevo.", "Vérifiez la date, le montant et les choix, puis réessayez."),
    "err_budget": ("Check the budget values and try again.", "Төсвийн утгуудаа шалгаад дахин оролдоно уу.", "예산 값을 확인하고 다시 시도하세요.", "请检查预算数值后重试。", "Revisa los valores del presupuesto e inténtalo de nuevo.", "Vérifiez les valeurs du budget, puis réessayez."),
    "err_transfer": ("Check the transfer values and try again.", "Шилжүүлгийн утгуудаа шалгаад дахин оролдоно уу.", "송금 값을 확인하고 다시 시도하세요.", "请检查转账数值后重试。", "Revisa los valores de la transferencia e inténtalo de nuevo.", "Vérifiez les valeurs du transfert, puis réessayez."),
    "cat_Food": ("Food", "Хоол", "식비", "餐饮", "Comida", "Alimentation"),
    "cat_Transport": ("Transport", "Тээвэр", "교통", "交通", "Transporte", "Transport"),
    "cat_Housing": ("Housing", "Орон сууц", "주거", "住房", "Vivienda", "Logement"),
    "cat_Tuition/School": ("Tuition/School", "Сургалт", "등록금/학업", "学费/学习", "Matrícula/Estudios", "Scolarité"),
    "cat_Phone/Internet": ("Phone/Internet", "Утас/Интернет", "통신비", "电话/网络", "Teléfono/Internet", "Téléphone/Internet"),
    "cat_Shopping": ("Shopping", "Худалдаа", "쇼핑", "购物", "Compras", "Achats"),
    "cat_Health": ("Health", "Эрүүл мэнд", "건강", "健康", "Salud", "Santé"),
    "cat_Entertainment": ("Entertainment", "Зугаа цэнгэл", "여가", "娱乐", "Entretenimiento", "Loisirs"),
    "cat_Transfer": ("Transfer", "Шилжүүлэг", "송금", "转账", "Transferencia", "Transfert"),
    "cat_Salary/Allowance": ("Salary/Allowance", "Цалин/Тэтгэлэг", "급여/용돈", "工资/零花钱", "Salario/Mesada", "Salaire/Argent de poche"),
    "cat_Other": ("Other", "Бусад", "기타", "其他", "Otro", "Autre"),
}
TR = {code: {k: v[i] for k, v in STRINGS.items()} for i, code in enumerate(LANG_ORDER)}

LOGO = ('<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">'
        '<circle cx="14" cy="14" r="13" fill="#15803d"/>'
        '<text x="14" y="19.5" text-anchor="middle" font-size="16" font-weight="700" '
        'fill="#fff" font-family="system-ui,sans-serif">&#162;</text></svg>')
FAVICON = "data:image/svg+xml," + quote(LOGO)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")


def t(key):
    lang = session.get("lang", "en")
    return TR.get(lang, TR["en"]).get(key) or TR["en"].get(key, key)


# ---------- templates ----------
BASE = """<!doctype html>
<html lang="{{ session.get('lang', 'en') }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="{{ FAVICON }}">
<title>{{ title }} · {{ t('app') }}</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f5f6f8;color:#1d2330}
header{background:#fff;border-bottom:1px solid #e3e6ec;padding:12px 16px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
main{max-width:900px;margin:0 auto;padding:16px}
.card{background:#fff;border:1px solid #e3e6ec;border-radius:12px;padding:16px;margin-bottom:16px}
input,select,button{font:inherit;padding:8px;border:1px solid #d0d5dd;border-radius:8px}
button{background:#2f6fed;color:#fff;border:none;cursor:pointer;font-weight:600}
form.grid{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end}
form.grid label{display:flex;flex-direction:column;font-size:.8rem;color:#6b7280}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{text-align:left;padding:8px;border-bottom:1px solid #e3e6ec}
td.r,th.r{text-align:right;white-space:nowrap}
.inc{color:#15803d}.exp{color:#b91c1c}
.bar{background:#e3e6ec;border-radius:6px;height:10px;overflow:hidden;margin:4px 0 12px}
.bar>div{background:#2f6fed;height:100%}
.warn{color:#b45309;font-weight:600}.over{color:#b91c1c;font-weight:600}
.flash{background:#fef3c7;padding:8px 12px;border-radius:8px;margin-bottom:12px}
</style></head><body>
<header><strong style="display:flex;align-items:center;gap:8px">{{ LOGO | safe }}{{ t('app') }}</strong>
<span><a href="{{ url_for('tips') }}">{{ t('tips') }}</a> · {% for code, name in LANGS.items() %}<a href="{{ url_for('set_lang', code=code) }}">{{ name }}</a> {% endfor %}</span>
<span>
<form method="post" action="{{ url_for('set_tz') }}" style="display:inline">
<select id="tzsel" name="tz" onchange="this.form.submit()" aria-label="Time zone">{% for z in TIMEZONES %}<option value="{{ z }}" {{ 'selected' if z == current_tz() }}>{{ z }}</option>{% endfor %}</select>
</form>
<span id="clock" style="font-variant-numeric:tabular-nums;margin-left:6px"></span>
</span>
{% if session.get('uid') %}<nav><a href="{{ url_for('dashboard') }}">{{ t('dashboard') }}</a> · <a href="{{ url_for('settings') }}">{{ t('settings') }}</a> · <a href="{{ url_for('logout') }}">{{ t('logout') }}</a></nav>{% endif %}
</header>
<main>
{% for m in get_flashed_messages() %}<div class="flash">{{ m }}</div>{% endfor %}
{% block content %}{% endblock %}
</main>
<script>
(function () {
  var el = document.getElementById('clock'), sel = document.getElementById('tzsel');
  function tick() {
    try {
      el.textContent = new Intl.DateTimeFormat(undefined, {
        timeZone: sel.value, dateStyle: 'medium', timeStyle: 'medium'
      }).format(new Date());
    } catch (e) { el.textContent = ''; }
  }
  tick(); setInterval(tick, 1000);
})();
</script>
</body></html>"""

AUTH = """{% extends "base.html" %}{% block content %}
<div class="card"><h2>{{ heading }}</h2>
<form method="post" class="grid">
<label>{{ t('email') }} <input type="email" name="email" required></label>
<label>{{ t('password_hint') }} <input type="password" name="password" minlength="8" required></label>
<button>{{ heading }}</button></form>
<p><a href="{{ alt_url }}">{{ alt_text }}</a></p></div>
{% endblock %}"""

DASHBOARD = """{% extends "base.html" %}{% block content %}
<div class="card">
<form method="get" class="grid"><label>{{ t('month') }} <input type="month" name="month" value="{{ month }}"></label><button>{{ t('show') }}</button></form>
</div>

<div class="card"><h3>{{ t('totals_for') }} {{ month }}</h3>
<table><tr><th>{{ t('currency') }}</th><th class="r">{{ t('income') }}</th><th class="r">{{ t('expenses') }}</th><th class="r">{{ t('net') }}</th></tr>
{% for cur in currencies %}
<tr><td>{{ cur }}</td>
<td class="r inc">{{ totals[cur]['inc'] | money(cur) }}</td>
<td class="r exp">{{ totals[cur]['exp'] | money(cur) }}</td>
<td class="r">{{ (totals[cur]['inc'] - totals[cur]['exp']) | money(cur) }}</td></tr>
{% endfor %}</table></div>

<div class="card"><h3>{{ t('pie_title') }}</h3>
<form method="get" class="grid"><input type="hidden" name="month" value="{{ month }}">
<label>{{ t('currency') }} <select name="cur" onchange="this.form.submit()">{% for c in currencies %}<option {{ 'selected' if c == cur }}>{{ c }}</option>{% endfor %}</select></label>
<noscript><button>{{ t('show') }}</button></noscript></form>
{% if legend %}<div style="display:flex;gap:24px;flex-wrap:wrap;align-items:center">
<div>{{ pie | safe }}</div>
<ul style="list-style:none;padding:0;margin:0">{% for L in legend %}<li style="margin-bottom:6px"><span style="display:inline-block;width:12px;height:12px;background:{{ L.color }};border-radius:3px;margin-right:6px"></span>{{ L.label }}: {{ L.value | money(cur) }} ({{ L.pct }}%)</li>{% endfor %}</ul></div>
{% else %}<p>{{ t('no_expenses') }}</p>{% endif %}</div>

<div class="card"><h3>{{ t('budgets') }}</h3>
{% for b in budgets %}
<div>{{ t('cat_' ~ b.category) }} ({{ b.currency }}): {{ b.spent | money(b.currency) }} {{ t('of') }} {{ b.limit_amount | money(b.currency) }}
{% if b.pct >= 100 %}<span class="over">{{ t('over_budget') }}</span>{% elif b.pct >= 80 %}<span class="warn">{{ t('almost_limit') }}</span>{% endif %}</div>
<div class="bar"><div style="width:{{ [b.pct, 100] | min }}%;{% if b.pct >= 100 %}background:#b91c1c{% elif b.pct >= 80 %}background:#b45309{% endif %}"></div></div>
{% else %}<p>{{ t('no_budgets') }}</p>{% endfor %}
<form method="post" action="{{ url_for('save_budget') }}" class="grid">
<input type="hidden" name="month" value="{{ month }}">
<label>{{ t('category') }} <select name="category">{% for c in categories %}<option value="{{ c }}">{{ t('cat_' ~ c) }}</option>{% endfor %}</select></label>
<label>{{ t('currency') }} <select name="currency">{% for c in currencies %}<option>{{ c }}</option>{% endfor %}</select></label>
<label>{{ t('monthly_limit') }} <input type="number" name="limit_amount" min="1" step="any" required></label>
<button>{{ t('save_budget') }}</button></form></div>

<div class="card"><h3>{{ t('add_transaction') }}</h3>
<form method="post" action="{{ url_for('add_tx') }}" class="grid">
<label>{{ t('date') }} <input type="date" name="date" required></label>
<label>{{ t('type') }} <select name="type"><option value="expense">{{ t('expense') }}</option><option value="income">{{ t('income') }}</option></select></label>
<label>{{ t('currency') }} <select name="currency">{% for c in currencies %}<option>{{ c }}</option>{% endfor %}</select></label>
<label>{{ t('amount') }} <input type="number" name="amount" min="0.01" step="any" required></label>
<label>{{ t('category') }} <select name="category">{% for c in categories %}<option value="{{ c }}">{{ t('cat_' ~ c) }}</option>{% endfor %}</select></label>
<label>{{ t('note') }} <input type="text" name="note" maxlength="120"></label>
<button>{{ t('add') }}</button></form></div>

<div class="card"><h3>{{ t('transactions') }}</h3>
<table><tr><th>{{ t('date') }}</th><th>{{ t('category') }}</th><th>{{ t('note') }}</th><th class="r">{{ t('amount') }}</th><th>{{ t('added') }} ({{ current_tz() }})</th><th></th></tr>
{% for tx in txs %}
<tr><td>{{ tx.date }}</td><td>{{ t('cat_' ~ tx.category) }}</td><td>{{ tx.note }}</td>
<td class="r {{ 'inc' if tx.type == 'income' else 'exp' }}">{{ '+' if tx.type == 'income' else '−' }}{{ tx.amount | money(tx.currency) }}</td>
<td>{{ tx.created_at | localtime() }}</td>
<td><form method="post" action="{{ url_for('delete_tx', tx_id=tx.id) }}"><button>{{ t('delete') }}</button></form></td></tr>
{% else %}<tr><td colspan="6">{{ t('no_transactions') }}</td></tr>{% endfor %}
</table></div>

<div class="card"><h3>{{ t('transfers_title') }}</h3>
<table><tr><th>{{ t('date') }}</th><th class="r">{{ t('sent') }}</th><th class="r">{{ t('rate') }}</th><th class="r">{{ t('krw_received') }}</th><th>{{ t('note') }}</th></tr>
{% for tr in transfers %}
<tr><td>{{ tr.date }}</td><td class="r">{{ tr.mnt_amount | money('MNT') }}</td><td class="r">{{ tr.rate }}</td>
<td class="r">{{ tr.krw_amount | money('KRW') }}</td><td>{{ tr.note }}</td></tr>
{% else %}<tr><td colspan="5">{{ t('no_transfers') }}</td></tr>{% endfor %}
</table>
<form method="post" action="{{ url_for('add_transfer') }}" class="grid" style="margin-top:12px">
<label>{{ t('date') }} <input type="date" name="date" required></label>
<label>{{ t('amount_sent_mnt') }} <input type="number" name="mnt_amount" min="1" step="any" required></label>
<label>{{ t('rate') }} <input type="number" name="rate" min="0.0001" step="any" required></label>
<label>{{ t('note') }} <input type="text" name="note" maxlength="120"></label>
<button>{{ t('log_transfer') }}</button></form></div>
{% endblock %}"""

SETTINGS = """{% extends "base.html" %}{% block content %}
<div class="card"><h3>{{ t('time_zone') }}</h3>
<p>{{ t('current_time') }}: {{ now }}</p>
<form method="post" class="grid">
<label>{{ t('time_zone') }} <select name="tz">{% for z in timezones %}<option value="{{ z }}" {{ 'selected' if z == current_tz() }}>{{ z }}</option>{% endfor %}</select></label>
<button>{{ t('save') }}</button></form></div>
{% endblock %}"""

TIPS_PAGE = """{% extends "base.html" %}{% block content %}
<div class="card"><h2>{{ t('tips') }}</h2>
<ol>{% for name, text in tips %}<li style="margin-bottom:10px"><strong>{{ name }}</strong>: {{ text }}</li>{% endfor %}</ol>
<p style="color:#6b7280;font-size:.85rem">General guidance only, not personalized financial advice.</p></div>
<div class="card"><h3>Quotes</h3>
{% for q, who in quotes %}<blockquote style="margin:0 0 12px;padding-left:12px;border-left:3px solid #2f6fed"><em>&ldquo;{{ q }}&rdquo;</em><div style="color:#6b7280;font-size:.85rem">&mdash; {{ who }}</div></blockquote>{% endfor %}
</div>
{% endblock %}"""

app.jinja_loader = DictLoader({"base.html": BASE, "auth.html": AUTH,
                               "dashboard.html": DASHBOARD, "settings.html": SETTINGS,
                               "tips.html": TIPS_PAGE})
app.jinja_env.globals["t"] = t
app.jinja_env.globals["LANGS"] = LANGS
app.jinja_env.globals["LOGO"] = LOGO
app.jinja_env.globals["FAVICON"] = FAVICON
app.jinja_env.globals["TIMEZONES"] = TIMEZONES
app.jinja_env.globals["current_tz"] = lambda: current_tz()


@app.template_filter("money")
def money(value, currency):
    return f"{value:,.0f} {currency}"


@app.template_filter("localtime")
def localtime(iso_utc, tz=None):
    tz = tz or current_tz()
    d = dt.datetime.fromisoformat(iso_utc).replace(tzinfo=dt.timezone.utc)
    return d.astimezone(ZoneInfo(tz)).strftime("%Y-%m-%d %H:%M")


PALETTE = ["#2f6fed", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6", "#ec4899",
           "#14b8a6", "#f97316", "#64748b", "#84cc16", "#06b6d4"]


def pie_svg(items):
    """Return an inline SVG pie chart for [(label, value), ...]."""
    total = sum(v for _, v in items)
    if total <= 0:
        return ""
    if len(items) == 1:
        return f'<svg viewBox="0 0 180 180" width="180" height="180"><circle cx="90" cy="90" r="90" fill="{PALETTE[0]}"/></svg>'
    paths, angle = [], -math.pi / 2
    for i, (label, v) in enumerate(items):
        sweep = v / total * 2 * math.pi
        x1, y1 = 90 + 90 * math.cos(angle), 90 + 90 * math.sin(angle)
        angle += sweep
        x2, y2 = 90 + 90 * math.cos(angle), 90 + 90 * math.sin(angle)
        large = 1 if sweep > math.pi else 0
        paths.append(f'<path d="M90,90 L{x1:.2f},{y1:.2f} A90,90 0 {large} 1 {x2:.2f},{y2:.2f} Z" '
                     f'fill="{PALETTE[i % len(PALETTE)]}"><title>{label}: {v:,.0f}</title></path>')
    return f'<svg viewBox="0 0 180 180" width="180" height="180">{"".join(paths)}</svg>'


TIPS = [
    ("Pay yourself first", "Move a fixed amount into savings as soon as income arrives, before spending on anything else."),
    ("Use the 50/30/20 guide", "Roughly 50% of income for needs, 30% for wants, and 20% for savings or debt repayment. Adjust it to your situation."),
    ("Build an emergency fund", "Aim to save enough to cover about 3 to 6 months of essential expenses."),
    ("Track every expense for a month", "Many people find small daily purchases add up to more than expected. Recording everything reveals the pattern."),
    ("Review subscriptions yearly", "Cancel services you no longer use, and check renewal prices."),
    ("Pay off high-interest debt first", "Credit card and other high-interest balances usually cost the most over time."),
    ("Set a monthly limit per category", "Limits make it easier to notice when a category is drifting over plan."),
    ("Compare costs before sending money abroad", "Fees and exchange rates vary between services, so check the total cost before each transfer."),
]

QUOTES = [
    ("Beware of little expenses. A small leak will sink a great ship.", "Benjamin Franklin"),
    ("Do not save what is left after spending; instead spend what is left after saving.", "Commonly attributed to Warren Buffett"),
    ("It is not how much we have, but how much we enjoy, that makes happiness.", "Commonly attributed to Charles Spurgeon"),
]


# ---------- database ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  tz TEXT NOT NULL DEFAULT 'Asia/Seoul');
CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  date TEXT NOT NULL, type TEXT NOT NULL, currency TEXT NOT NULL,
  amount REAL NOT NULL, category TEXT NOT NULL, note TEXT DEFAULT '',
  created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS budgets (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  month TEXT NOT NULL, category TEXT NOT NULL, currency TEXT NOT NULL,
  limit_amount REAL NOT NULL,
  UNIQUE(user_id, month, category, currency));
CREATE TABLE IF NOT EXISTS transfers (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  date TEXT NOT NULL, mnt_amount REAL NOT NULL, rate REAL NOT NULL,
  krw_amount REAL NOT NULL, note TEXT DEFAULT '', created_at TEXT NOT NULL);
"""
with app.app_context():
    get_db().executescript(SCHEMA)


# ---------- helpers ----------
def utc_now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0, tzinfo=None).isoformat()


def current_user():
    if "uid" not in session:
        return None
    return get_db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()


def current_tz():
    if "uid" in session:
        u = current_user()
        if u is not None:
            return u["tz"]
    return session.get("tz", "UTC")


def local_now(_user=None):
    return dt.datetime.now(ZoneInfo(current_tz()))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def month_bounds(month):
    try:
        y, m = map(int, month.split("-"))
        dt.date(y, m, 1)
    except (ValueError, AttributeError):
        abort(400)
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y:04d}-{m:02d}-01", f"{ny:04d}-{nm:02d}-01"


@app.get("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
    return redirect(request.referrer or url_for("login"))


# ---------- accounts ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        if "@" not in email or len(pw) < 8:
            flash(t("err_signup"))
        else:
            db = get_db()
            try:
                cur = db.execute("INSERT INTO users (email, password_hash) VALUES (?,?)",
                                 (email, generate_password_hash(pw)))
                db.commit()
                session["uid"] = cur.lastrowid
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash(t("err_email_taken"))
    return render_template_string(AUTH, title=t("signup"), heading=t("create_account"),
                                  alt_url=url_for("login"), alt_text=t("have_account"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        row = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if row and check_password_hash(row["password_hash"], pw):
            session["uid"] = row["id"]
            return redirect(url_for("dashboard"))
        flash(t("err_login"))
    return render_template_string(AUTH, title=t("login"), heading=t("login"),
                                  alt_url=url_for("signup"), alt_text=t("no_account"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- dashboard ----------
@app.route("/")
@login_required
def dashboard():
    user = current_user()
    db = get_db()
    month = request.args.get("month") or local_now(user).strftime("%Y-%m")
    start, end = month_bounds(month)

    txs = db.execute("""SELECT * FROM transactions WHERE user_id=? AND date>=? AND date<?
                        ORDER BY date DESC, id DESC""", (user["id"], start, end)).fetchall()
    totals = {c: {"inc": 0.0, "exp": 0.0} for c in CURRENCIES}
    by_cat = {}
    for tx in txs:
        totals[tx["currency"]]["inc" if tx["type"] == "income" else "exp"] += tx["amount"]
        if tx["type"] == "expense":
            key = (tx["category"], tx["currency"])
            by_cat[key] = by_cat.get(key, 0) + tx["amount"]

    cat_rows = []
    for cur in CURRENCIES:
        items = sorted(((c, v) for (c, cc), v in by_cat.items() if cc == cur), key=lambda x: -x[1])
        top = items[0][1] if items else 1
        for c, v in items:
            cat_rows.append({"category": c, "currency": cur, "total": v, "pct": round(v / top * 100)})

    budgets = []
    for b in db.execute("SELECT * FROM budgets WHERE user_id=? AND month=? ORDER BY category",
                        (user["id"], month)).fetchall():
        spent = db.execute("""SELECT COALESCE(SUM(amount),0) FROM transactions
                              WHERE user_id=? AND type='expense' AND category=? AND currency=?
                              AND date>=? AND date<?""",
                           (user["id"], b["category"], b["currency"], start, end)).fetchone()[0]
        pct = spent / b["limit_amount"] * 100 if b["limit_amount"] else 0
        budgets.append({**dict(b), "spent": spent, "pct": round(pct)})

    transfers = db.execute("""SELECT * FROM transfers WHERE user_id=? AND date>=? AND date<?
                              ORDER BY date DESC, id DESC""", (user["id"], start, end)).fetchall()

    cur = request.args.get("cur", "KRW")
    if cur not in CURRENCIES:
        cur = "KRW"
    pie_items = [(r["category"], r["total"]) for r in cat_rows if r["currency"] == cur]
    pie_total = sum(v for _, v in pie_items)
    pie = pie_svg(pie_items)
    legend = [{"label": t("cat_" + c), "value": v, "pct": round(v / pie_total * 100),
               "color": PALETTE[i % len(PALETTE)]} for i, (c, v) in enumerate(pie_items)]

    return render_template_string(DASHBOARD, title=t("dashboard"), user=user, month=month,
                                  currencies=CURRENCIES, categories=CATEGORIES, totals=totals,
                                  by_cat=cat_rows, budgets=budgets, txs=txs, transfers=transfers,
                                  cur=cur, pie=pie, legend=legend)


@app.post("/transactions")
@login_required
def add_tx():
    f = request.form
    try:
        date = dt.date.fromisoformat(f["date"]).isoformat()
        amount = float(f["amount"])
        if amount <= 0 or f["type"] not in ("income", "expense") \
           or f["currency"] not in CURRENCIES or f["category"] not in CATEGORIES:
            raise ValueError
    except (KeyError, ValueError):
        flash(t("err_tx"))
        return redirect(url_for("dashboard"))
    db = get_db()
    db.execute("""INSERT INTO transactions (user_id, date, type, currency, amount, category, note, created_at)
                  VALUES (?,?,?,?,?,?,?,?)""",
               (session["uid"], date, f["type"], f["currency"], amount, f["category"],
                f.get("note", "").strip()[:120], utc_now_iso()))
    db.commit()
    return redirect(url_for("dashboard", month=date[:7]))


@app.post("/transactions/<int:tx_id>/delete")
@login_required
def delete_tx(tx_id):
    db = get_db()
    db.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (tx_id, session["uid"]))
    db.commit()
    return redirect(url_for("dashboard"))


@app.post("/budgets")
@login_required
def save_budget():
    f = request.form
    try:
        month = f["month"]
        month_bounds(month)
        limit = float(f["limit_amount"])
        if limit <= 0 or f["category"] not in CATEGORIES or f["currency"] not in CURRENCIES:
            raise ValueError
    except (KeyError, ValueError):
        flash(t("err_budget"))
        return redirect(url_for("dashboard"))
    db = get_db()
    db.execute("""INSERT INTO budgets (user_id, month, category, currency, limit_amount)
                  VALUES (?,?,?,?,?)
                  ON CONFLICT(user_id, month, category, currency)
                  DO UPDATE SET limit_amount=excluded.limit_amount""",
               (session["uid"], month, f["category"], f["currency"], limit))
    db.commit()
    return redirect(url_for("dashboard", month=month))


@app.post("/transfers")
@login_required
def add_transfer():
    f = request.form
    try:
        date = dt.date.fromisoformat(f["date"]).isoformat()
        mnt = float(f["mnt_amount"])
        rate = float(f["rate"])
        if mnt <= 0 or rate <= 0:
            raise ValueError
    except (KeyError, ValueError):
        flash(t("err_transfer"))
        return redirect(url_for("dashboard"))
    db = get_db()
    db.execute("""INSERT INTO transfers (user_id, date, mnt_amount, rate, krw_amount, note, created_at)
                  VALUES (?,?,?,?,?,?,?)""",
               (session["uid"], date, mnt, rate, mnt * rate, f.get("note", "").strip()[:120], utc_now_iso()))
    db.commit()
    return redirect(url_for("dashboard", month=date[:7]))


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        tz = request.form.get("tz", "")
        if tz in TIMEZONES:
            db = get_db()
            db.execute("UPDATE users SET tz=? WHERE id=?", (tz, session["uid"]))
            db.commit()
            session["tz"] = tz
            flash(t("tz_updated"))
        else:
            flash(t("tz_unknown"))
    user = current_user()
    return render_template_string(SETTINGS, title=t("settings"), user=user, timezones=TIMEZONES,
                                  now=local_now(user).strftime("%Y-%m-%d %H:%M %Z"))


@app.post("/timezone")
def set_tz():
    tz = request.form.get("tz", "")
    if tz in TIMEZONES:
        session["tz"] = tz
        if "uid" in session:
            db = get_db()
            db.execute("UPDATE users SET tz=? WHERE id=?", (tz, session["uid"]))
            db.commit()
    return redirect(request.referrer or url_for("login"))


@app.get("/tips")
def tips():
    return render_template_string(TIPS_PAGE, title=t("tips"), tips=TIPS, quotes=QUOTES)


if __name__ == "__main__":
    app.run(debug=False)
