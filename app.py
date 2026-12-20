import math
from urllib.parse import quote
from html import escape
import random
import json
import time
import urllib.request
import os
import psycopg
from psycopg.rows import dict_row
import datetime as dt
from functools import wraps
from zoneinfo import ZoneInfo, available_timezones

from flask import Flask, g, flash, redirect, render_template_string, request, session, url_for, abort
from jinja2 import DictLoader
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE_URL = os.environ.get("DATABASE_URL", "")
CURRENCIES = ["KRW", "MNT", "USD", "EUR", "JPY", "CNY", "GBP", "AUD", "CAD", "CHF", "HKD", "SGD", "NZD",
              "INR", "PKR", "BDT", "LKR", "NPR", "THB", "VND", "IDR", "MYR", "PHP", "TWD", "KZT", "RUB",
              "UAH", "TRY", "AED", "SAR", "QAR", "KWD", "ILS", "EGP", "ZAR", "NGN", "KES", "MXN", "BRL",
              "ARS", "CLP", "COP", "PEN", "SEK", "NOK", "DKK", "PLN", "CZK", "HUF"]
ZERO_DECIMAL = {"KRW", "MNT", "JPY", "VND", "IDR", "CLP"}
COUNTRY = {
    "KRW": "South Korea", "MNT": "Mongolia", "USD": "United States", "EUR": "Eurozone",
    "JPY": "Japan", "CNY": "China", "GBP": "United Kingdom", "AUD": "Australia", "CAD": "Canada",
    "CHF": "Switzerland", "HKD": "Hong Kong", "SGD": "Singapore", "NZD": "New Zealand", "INR": "India",
    "PKR": "Pakistan", "BDT": "Bangladesh", "LKR": "Sri Lanka", "NPR": "Nepal", "THB": "Thailand",
    "VND": "Vietnam", "IDR": "Indonesia", "MYR": "Malaysia", "PHP": "Philippines", "TWD": "Taiwan",
    "KZT": "Kazakhstan", "RUB": "Russia", "UAH": "Ukraine", "TRY": "Turkey", "AED": "United Arab Emirates",
    "SAR": "Saudi Arabia", "QAR": "Qatar", "KWD": "Kuwait", "ILS": "Israel", "EGP": "Egypt",
    "ZAR": "South Africa", "NGN": "Nigeria", "KES": "Kenya", "MXN": "Mexico", "BRL": "Brazil",
    "ARS": "Argentina", "CLP": "Chile", "COP": "Colombia", "PEN": "Peru", "SEK": "Sweden",
    "NOK": "Norway", "DKK": "Denmark", "PLN": "Poland", "CZK": "Czech Republic", "HUF": "Hungary",
}


def cur_label(code):
    return f"{COUNTRY.get(code, code)} ({code})"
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
    "tip_of_day": ("Tip of the day", "Өдрийн зөвлөгөө", "오늘의 팁", "今日建议", "Consejo del día", "Conseil du jour"),
    "theme": ("Theme", "Загвар", "테마", "主题", "Tema", "Thème"),
    "light": ("Light", "Гэрэлтэй", "라이트", "浅色", "Claro", "Clair"),
    "dark": ("Dark", "Харанхуй", "다크", "深色", "Oscuro", "Sombre"),
    "custom_category": ("Your own category (if Other)", "Өөрийн ангилал (Бусад бол)", "직접 입력 카테고리 (기타 선택 시)", "自定义分类（选择其他时）", "Tu propia categoría (si eliges Otro)", "Votre propre catégorie (si Autre)"),
    "chart_type": ("Chart type", "Диаграммын төрөл", "차트 유형", "图表类型", "Tipo de gráfico", "Type de graphique"),
    "chart_pie": ("Pie", "Дугуй", "원형", "饼图", "Circular", "Camembert"),
    "chart_donut": ("Donut", "Цагираг", "도넛", "环形图", "Anillo", "Anneau"),
    "chart_bar": ("Bar", "Багана", "막대", "柱状图", "Barras", "Barres"),
    "summary": ("Summary", "Товч", "요약", "概览", "Resumen", "Résumé"),
    "recent_transactions": ("Recent transactions", "Сүүлийн гүйлгээнүүд", "최근 거래", "最近交易", "Transacciones recientes", "Transactions récentes"),
    "quick_access": ("Quick access", "Шуурхай хандалт", "빠른 실행", "快捷操作", "Acceso rápido", "Accès rapide"),
    "monthly_report": ("Monthly report", "Сарын тайлан", "월간 리포트", "月度报告", "Informe mensual", "Rapport mensuel"),
    "daily_spending": ("Daily spending", "Өдрийн зарлага", "일별 지출", "每日支出", "Gasto diario", "Dépenses quotidiennes"),
    "new_expense": ("+ New expense", "+ Шинэ зарлага", "+ 지출 추가", "+ 新增支出", "+ Nuevo gasto", "+ Nouvelle dépense"),
    "set_budget": ("+ Set budget", "+ Төсөв тогтоох", "+ 예산 설정", "+ 设置预算", "+ Nuevo presupuesto", "+ Définir un budget"),
    "popup_setting": ("Tip & quote popup at startup", "Эхлэх үеийн зөвлөгөөний цонх", "시작 시 팁 팝업", "启动时显示提示弹窗", "Ventana de consejos al inicio", "Fenêtre de conseils au démarrage"),
    "on": ("On", "Асаалттай", "켜기", "开启", "Activado", "Activé"),
    "off": ("Off", "Унтраалттай", "끄기", "关闭", "Desactivado", "Désactivé"),
    "popup_saved": ("Popup setting saved.", "Цонхны тохиргоо хадгалагдлаа.", "팝업 설정이 저장되었습니다.", "弹窗设置已保存。", "Configuración de ventana guardada.", "Paramètre de fenêtre enregistré."),
    "live_rates": ("Live exchange rates", "Валютын ханш", "실시간 환율", "实时汇率", "Tipos de cambio en vivo", "Taux de change en direct"),
    "rates_base": ("Base currency", "Суурь валют", "기준 통화", "基准货币", "Moneda base", "Devise de base"),
    "rates_updated": ("Updated", "Шинэчлэгдсэн", "업데이트", "更新时间", "Actualizado", "Mis à jour"),
    "rates_unavailable": ("Rates are unavailable right now. Try again later.", "Ханш одоогоор боломжгүй байна. Дараа дахин оролдоно уу.", "지금은 환율을 불러올 수 없습니다. 나중에 다시 시도하세요.", "暂时无法获取汇率，请稍后再试。", "Los tipos no están disponibles ahora. Inténtalo más tarde.", "Les taux sont indisponibles pour le moment. Réessayez plus tard."),
    "exchange_rate": ("Rate", "Ханш", "환율", "汇率", "Tipo de cambio", "Taux"),
    "rates_refreshed": ("Exchange rates were updated", "Валютын ханш шинэчлэгдлээ", "환율이 업데이트되었습니다", "汇率已更新", "Los tipos de cambio se han actualizado", "Les taux de change ont été mis à jour"),
    "from_currency": ("From", "Аль валютаас", "보내는 통화", "从", "De", "De"),
    "to_currency": ("To", "Аль валют руу", "받는 통화", "到", "A", "Vers"),
    "convert": ("Convert", "Хөрвүүлэх", "변환", "换算", "Convertir", "Convertir"),
    "transfer_saved": ("Transfer saved.", "Шилжүүлэг хадгалагдлаа.", "송금이 저장되었습니다.", "转账已保存。", "Transferencia guardada.", "Transfert enregistré."),
    "err_balance": ("Not enough MNT balance for this transfer.", "MNT үлдэгдэл хүрэлцэхгүй байна.", "MNT 잔액이 부족합니다.", "MNT 余额不足。", "Saldo de MNT insuficiente.", "Solde MNT insuffisant."),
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
_key_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "secret_key.txt")
app.secret_key = os.environ.get("SECRET_KEY") or (
    open(_key_file).read().strip() if os.path.exists(_key_file) else "dev-only-change-me")


def t(key):
    lang = session.get("lang", "en")
    return TR.get(lang, TR["en"]).get(key) or TR["en"].get(key, key)


# ---------- templates ----------
BASE = """<!doctype html>
<html lang="{{ session.get('lang', 'en') }}" data-theme="{{ theme() }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="{{ FAVICON }}">
<title>{{ title }} · {{ t('app') }}</title>
<style>
:root{--bg:#0e1014;--side:#14171d;--card:#1a1e26;--line:#272d38;--text:#e6e9ef;--muted:#8b93a1;--accent:#19d3a2;--inc:#34d399;--exp:#f87171;--warn:#fbbf24;--input:#0e1014;--hole:#1a1e26;--flash:#3b2f0d}
html[data-theme="light"]{--bg:#f4f5f8;--side:#ffffff;--card:#ffffff;--line:#e3e6ec;--text:#1d2330;--muted:#6b7280;--accent:#0f9f7a;--inc:#15803d;--exp:#b91c1c;--warn:#b45309;--input:#ffffff;--hole:#ffffff;--flash:#fef3c7}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--text);font-size:15px}
a{color:var(--accent);text-decoration:none}
h2,h3,h4{margin:0 0 12px;font-weight:600}
h3{font-size:1rem}
.shell{display:grid;grid-template-columns:220px 1fr;min-height:100vh}
.side{background:var(--side);border-right:1px solid var(--line);padding:20px 14px;display:flex;flex-direction:column;gap:18px}
.brand{display:flex;align-items:center;gap:8px;font-weight:700;color:var(--text);font-size:1.1rem;padding:0 6px}
.me{text-align:center;padding:8px 0}
.avatar{width:56px;height:56px;border-radius:50%;background:var(--accent);color:#06241c;display:flex;align-items:center;justify-content:center;margin:0 auto 8px;font-size:1.3rem;font-weight:700}
.who{color:var(--muted);font-size:.8rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.side nav{display:flex;flex-direction:column;gap:4px}
.side nav a{color:var(--text);padding:10px 12px;border-radius:10px}
.side nav a.on,.side nav a:hover{background:var(--card);color:var(--accent)}
.langs{margin-top:auto;font-size:.8rem;display:flex;flex-wrap:wrap;gap:8px}
.langs a{color:var(--muted)}
.main{padding:20px 24px;min-width:0}
.topbar{display:flex;justify-content:flex-end;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:16px;color:var(--muted);font-size:.9rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:16px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.quick-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.qbtn{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px;color:var(--text);text-align:center;font-weight:600}
.qbtn:hover{border-color:var(--accent);color:var(--accent)}
input,select,button{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--input);color:var(--text)}
button{background:var(--accent);color:#06241c;border:none;cursor:pointer;font-weight:700}
form.grid{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end}
form.grid label{display:flex;flex-direction:column;font-size:.8rem;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{text-align:left;padding:9px 6px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:500}
td.r,th.r{text-align:right;white-space:nowrap}
.inc{color:var(--inc)}.exp{color:var(--exp)}
.bar{background:var(--line);border-radius:6px;height:10px;overflow:hidden;margin:4px 0 12px}
.bar>div{background:var(--accent);height:100%}
.warn{color:var(--warn);font-weight:600}.over{color:var(--exp);font-weight:600}
.flash{background:var(--flash);padding:8px 12px;border-radius:8px;margin-bottom:12px}
.hole{fill:var(--hole)}
.guest{padding:12px 16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;border-bottom:1px solid var(--line);background:var(--side)}
.guest-wrap{max-width:900px;margin:0 auto;padding:16px}
@media (max-width:760px){.shell{grid-template-columns:1fr}.side{border-right:none;border-bottom:1px solid var(--line)}.grid2{grid-template-columns:1fr}}
</style></head><body>
{% macro controls() -%}
<form method="post" action="{{ url_for('set_tz') }}" style="display:inline">
<select id="tzsel" name="tz" onchange="this.form.submit()" aria-label="Time zone">{% for z in TIMEZONES %}<option value="{{ z }}" {{ 'selected' if z == current_tz() }}>{{ z }}</option>{% endfor %}</select>
</form>
<span id="clock" style="font-variant-numeric:tabular-nums"></span>
{%- endmacro %}
{% if session.get('uid') %}
<div class="shell">
<aside class="side">
  <a class="brand" href="{{ url_for('dashboard') }}">{{ LOGO | safe }}<span>{{ t('app') }}</span></a>
  <div class="me"><div class="avatar">{{ me_initial() }}</div><div class="who">{{ me_email() }}</div></div>
  <nav>
    <a href="{{ url_for('dashboard') }}" class="{{ 'on' if request.endpoint == 'dashboard' }}">{{ t('dashboard') }}</a>
    <a href="{{ url_for('settings') }}" class="{{ 'on' if request.endpoint == 'settings' }}">{{ t('settings') }}</a>
    <a href="{{ url_for('logout') }}">{{ t('logout') }}</a>
  </nav>
  <div class="langs">{% for code, name in LANGS.items() %}<a href="{{ url_for('set_lang', code=code) }}">{{ name }}</a>{% endfor %}</div>
</aside>
<div class="main">
<div class="topbar">{{ controls() }}</div>
{% else %}
<div class="guest">
  <a class="brand" href="{{ url_for('login') }}">{{ LOGO | safe }}{{ t('app') }}</a>
  <div class="topbar" style="margin:0">{{ controls() }}</div>
  <div class="langs">{% for code, name in LANGS.items() %}<a href="{{ url_for('set_lang', code=code) }}">{{ name }}</a>{% endfor %}</div>
</div>
<div class="guest-wrap">
{% endif %}
{% for m in get_flashed_messages() %}<div class="flash">{{ m }}</div>{% endfor %}
{% block content %}{% endblock %}
{% if session.get('uid') %}
</div></div>
{% else %}
</div>
{% endif %}
{% set pop = popup_content() %}
{% if pop %}{% set tip, quote = pop %}
<div id="tipModal" style="position:fixed;inset:0;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;z-index:50;padding:16px">
<div class="card" style="max-width:440px;width:100%;position:relative;margin:0">
<button type="button" onclick="document.getElementById('tipModal').remove()" aria-label="Close" style="position:absolute;top:8px;right:8px;background:none;color:var(--text);font-size:1.3rem;padding:0 6px">&times;</button>
<h3 style="margin-top:0">{{ t('tip_of_day') }}</h3>
<p><strong>{{ tip[0] }}</strong>: {{ tip[1] }}</p>
<hr style="border:0;border-top:1px solid var(--line)">
<blockquote style="margin:12px 0 0;padding-left:12px;border-left:3px solid var(--accent)"><em>&ldquo;{{ quote[0] }}&rdquo;</em><div style="color:var(--muted);font-size:.85rem">&mdash; {{ quote[1] }}</div></blockquote>
</div></div>
{% endif %}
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
<div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
<h2 style="margin:0">{{ t('dashboard') }}</h2>
<form method="get" class="grid"><label>{{ t('month') }} <input type="month" name="month" value="{{ month }}"></label><button>{{ t('show') }}</button></form>
</div>

<div class="card"><h3>{{ t('quick_access') }}</h3>
<div class="quick-grid">
<a class="qbtn" href="#add-tx">{{ t('new_expense') }}</a>
<a class="qbtn" href="#budget">{{ t('set_budget') }}</a>
<a class="qbtn" href="#transfer">{{ t('log_transfer') }}</a>
</div></div>

<div class="grid2">
<div class="card"><h3>{{ t('summary') }} · {{ month }}</h3>
<table>
{% for c in currencies %}{% if totals[c]['inc'] or totals[c]['exp'] %}
<tr><td>{{ c }} · {{ t('net') }}</td><td class="r">{{ (totals[c]['inc'] - totals[c]['exp']) | money(c) }}</td></tr>
{% endif %}{% endfor %}
<tr><td>{{ t('over_budget') }}</td><td class="r">{{ over_count }}</td></tr>
<tr><td>{{ t('transfers_title') }}</td><td class="r">{{ transfers | length }}</td></tr>
</table></div>

<div class="card"><h3>{{ t('recent_transactions') }}</h3>
<table>
<tr><th>{{ t('date') }}</th><th>{{ t('category') }}</th><th class="r">{{ t('amount') }}</th></tr>
{% for tx in txs[:5] %}
<tr><td>{{ tx.date }}</td><td>{{ cat_label(tx.category) }}</td>
<td class="r {{ 'inc' if tx.type == 'income' else 'exp' }}">{{ '+' if tx.type == 'income' else '−' }}{{ tx.amount | money(tx.currency) }}</td></tr>
{% else %}<tr><td colspan="3">{{ t('no_transactions') }}</td></tr>{% endfor %}
</table></div>
</div>

<div class="card"><h3>{{ t('live_rates') }}</h3>
<form method="get" class="grid"><input type="hidden" name="month" value="{{ month }}">
<label>{{ t('amount') }} <input type="number" name="amount" min="0" step="any" value="{{ fx_amount }}"></label>
<label>{{ t('from_currency') }} <select name="from">{% for c in currencies %}<option value="{{ c }}" {{ 'selected' if c == fx_from }}>{{ cur_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('to_currency') }} <select name="to">{% for c in currencies %}<option value="{{ c }}" {{ 'selected' if c == fx_to }}>{{ cur_label(c) }}</option>{% endfor %}</select></label>
<button>{{ t('convert') }}</button></form>
{% if fx_pair %}
<p style="font-size:1.2rem;margin:14px 0 4px"><strong>{{ "{:,.2f}".format(fx_amount) }} {{ fx_from }} = {{ "{:,.2f}".format(fx_result) }} {{ fx_to }}</strong></p>
<p style="color:var(--muted);font-size:.9rem">1 {{ fx_from }} = {{ "{:,.4f}".format(fx_pair) }} {{ fx_to }}</p>
<p style="color:var(--muted);font-size:.85rem">{{ t('rates_updated') }}: {{ rates_at }}</p>
{% else %}<p>{{ t('rates_unavailable') }}</p>{% endif %}
</div>

<div class="card"><h3>{{ t('monthly_report') }}</h3>
<form method="get" class="grid" style="margin-bottom:12px"><input type="hidden" name="month" value="{{ month }}">
<label>{{ t('currency') }} <select name="cur" onchange="this.form.submit()">{% for c in currencies %}<option value="{{ c }}" {{ 'selected' if c == cur }}>{{ cur_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('chart_type') }} <select name="chart" onchange="this.form.submit()"><option value="pie" {{ 'selected' if chart == 'pie' }}>{{ t('chart_pie') }}</option><option value="donut" {{ 'selected' if chart == 'donut' }}>{{ t('chart_donut') }}</option><option value="bar" {{ 'selected' if chart == 'bar' }}>{{ t('chart_bar') }}</option></select></label>
<noscript><button>{{ t('show') }}</button></noscript></form>
<div class="grid2">
<div><h4>{{ t('pie_title') }} · {{ cur }}</h4>
{% if legend %}<div>{{ pie | safe }}</div>
<ul style="list-style:none;padding:0;margin:8px 0 0">{% for L in legend %}<li style="margin-bottom:6px"><span style="display:inline-block;width:12px;height:12px;background:{{ L.color }};border-radius:3px;margin-right:6px"></span>{{ L.label }}: {{ L.value | money(cur) }} ({{ L.pct }}%)</li>{% endfor %}</ul>
{% else %}<p>{{ t('no_expenses') }}</p>{% endif %}</div>
<div><h4>{{ t('daily_spending') }} · {{ cur }}</h4>{% if daily %}{{ daily | safe }}{% else %}<p>{{ t('no_expenses') }}</p>{% endif %}</div>
</div></div>

<div class="card" id="add-tx"><h3>{{ t('add_transaction') }}</h3>
<form method="post" action="{{ url_for('add_tx') }}" class="grid">
<label>{{ t('date') }} <input type="date" name="date" required></label>
<label>{{ t('type') }} <select name="type"><option value="expense">{{ t('expense') }}</option><option value="income">{{ t('income') }}</option></select></label>
<label>{{ t('currency') }} <select name="currency">{% for c in currencies %}<option value="{{ c }}">{{ cur_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('category') }} <select name="category">{% for c in categories %}<option value="{{ c }}">{{ cat_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('custom_category') }} <input type="text" name="custom_category" maxlength="40"></label>
<label>{{ t('amount') }} <input type="number" name="amount" min="0.01" step="any" required></label>
<label>{{ t('note') }} <input type="text" name="note" maxlength="120"></label>
<button>{{ t('add') }}</button></form></div>

<div class="card" id="budget"><h3>{{ t('budgets') }}</h3>
{% for b in budgets %}
<div>{{ cat_label(b.category) }} ({{ b.currency }}): {{ b.spent | money(b.currency) }} {{ t('of') }} {{ b.limit_amount | money(b.currency) }}
{% if b.pct >= 100 %}<span class="over">{{ t('over_budget') }}</span>{% elif b.pct >= 80 %}<span class="warn">{{ t('almost_limit') }}</span>{% endif %}</div>
<div class="bar"><div style="width:{{ [b.pct, 100] | min }}%;{% if b.pct >= 100 %}background:var(--exp){% elif b.pct >= 80 %}background:var(--warn){% endif %}"></div></div>
{% else %}<p>{{ t('no_budgets') }}</p>{% endfor %}
<form method="post" action="{{ url_for('save_budget') }}" class="grid">
<input type="hidden" name="month" value="{{ month }}">
<label>{{ t('category') }} <select name="category">{% for c in categories %}<option value="{{ c }}">{{ cat_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('currency') }} <select name="currency">{% for c in currencies %}<option value="{{ c }}">{{ cur_label(c) }}</option>{% endfor %}</select></label>
<label>{{ t('monthly_limit') }} <input type="number" name="limit_amount" min="1" step="any" required></label>
<button>{{ t('save_budget') }}</button></form></div>

<div class="card"><h3>{{ t('transactions') }}</h3>
<div class="table-wrap" style="overflow-x:auto"><table>
<tr><th>{{ t('date') }}</th><th>{{ t('category') }}</th><th>{{ t('note') }}</th><th class="r">{{ t('amount') }}</th><th>{{ t('added') }}</th><th></th></tr>
{% for tx in txs %}
<tr><td>{{ tx.date }}</td><td>{{ cat_label(tx.category) }}</td><td>{{ tx.note }}</td>
<td class="r {{ 'inc' if tx.type == 'income' else 'exp' }}">{{ '+' if tx.type == 'income' else '−' }}{{ tx.amount | money(tx.currency) }}</td>
<td>{{ tx.created_at | localtime }}</td>
<td><form method="post" action="{{ url_for('delete_tx', tx_id=tx.id) }}"><button>{{ t('delete') }}</button></form></td></tr>
{% else %}<tr><td colspan="6">{{ t('no_transactions') }}</td></tr>{% endfor %}
</table></div></div>

<div class="card" id="transfer"><h3>{{ t('transfers_title') }}</h3>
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
<div class="card"><h3>{{ t('theme') }}</h3>
<form method="post" action="{{ url_for('set_theme') }}" class="grid">
<label>{{ t('theme') }} <select name="theme"><option value="light" {{ 'selected' if theme() == 'light' }}>{{ t('light') }}</option><option value="dark" {{ 'selected' if theme() == 'dark' }}>{{ t('dark') }}</option></select></label>
<button>{{ t('save') }}</button></form></div>
<div class="card"><h3>{{ t('popup_setting') }}</h3>
<form method="post" action="{{ url_for('set_popup') }}" class="grid">
<label>{{ t('popup_setting') }} <select name="popup"><option value="on" {{ 'selected' if popup_on() }}>{{ t('on') }}</option><option value="off" {{ 'selected' if not popup_on() }}>{{ t('off') }}</option></select></label>
<button>{{ t('save') }}</button></form></div>
{% endblock %}"""

app.jinja_loader = DictLoader({"base.html": BASE, "auth.html": AUTH,
                               "dashboard.html": DASHBOARD, "settings.html": SETTINGS})
app.jinja_env.globals["t"] = t
app.jinja_env.globals["LANGS"] = LANGS
app.jinja_env.globals["LOGO"] = LOGO
app.jinja_env.globals["FAVICON"] = FAVICON
app.jinja_env.globals["TIMEZONES"] = TIMEZONES
app.jinja_env.globals["current_tz"] = lambda: current_tz()


@app.template_filter("money")
def money(value, currency):
    d = 0 if currency in ZERO_DECIMAL else 2
    return f"{value:,.{d}f} {currency}"


@app.template_filter("localtime")
def localtime(stamp, tz=None):
    tz = tz or current_tz()
    d = stamp if isinstance(stamp, dt.datetime) else dt.datetime.fromisoformat(stamp)
    d = d.replace(tzinfo=dt.timezone.utc)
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


def chart_svg(items, kind="pie"):
    total = sum(v for _, v in items)
    if total <= 0:
        return ""
    if kind == "bar":
        row, width, label_w = 30, 360, 130
        biggest = max(v for _, v in items)
        height = row * len(items) + 8
        parts = []
        for i, (label, v) in enumerate(items):
            y = 4 + i * row
            w = max(2.0, (width - label_w - 70) * v / biggest)
            parts.append(
                f'<text x="0" y="{y + 18}" font-size="13" fill="currentColor">{escape(label)}</text>'
                f'<rect x="{label_w}" y="{y + 4}" width="{w:.1f}" height="18" rx="4" fill="{PALETTE[i % len(PALETTE)]}"/>'
                f'<text x="{label_w + w + 6:.1f}" y="{y + 18}" font-size="12" fill="currentColor">{v:,.0f}</text>')
        return f'<svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px">{"".join(parts)}</svg>'
    size = 180
    c = size / 2
    parts = []
    if len(items) == 1:
        parts.append(f'<circle cx="{c}" cy="{c}" r="{c}" fill="{PALETTE[0]}"/>')
    else:
        angle = -math.pi / 2
        for i, (label, v) in enumerate(items):
            sweep = v / total * 2 * math.pi
            x1, y1 = c + c * math.cos(angle), c + c * math.sin(angle)
            angle += sweep
            x2, y2 = c + c * math.cos(angle), c + c * math.sin(angle)
            large = 1 if sweep > math.pi else 0
            parts.append(f'<path d="M{c},{c} L{x1:.2f},{y1:.2f} A{c},{c} 0 {large} 1 {x2:.2f},{y2:.2f} Z" '
                         f'fill="{PALETTE[i % len(PALETTE)]}"><title>{escape(label)}: {v:,.0f}</title></path>')
    if kind == "donut":
        parts.append(f'<circle cx="{c}" cy="{c}" r="{c * 0.55}" class="hole"/>')
    return f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}">{"".join(parts)}</svg>'


def daily_svg(days):
    peak = max((v for _, v in days), default=0)
    if peak <= 0:
        return ""
    w, h, pad = 560, 170, 22
    n = len(days)
    bw = (w - 10) / n
    parts = []
    for i, (label, v) in enumerate(days):
        bh = (h - pad - 8) * v / peak
        x = 5 + i * bw
        parts.append(f'<rect x="{x + bw * 0.15:.1f}" y="{h - pad - bh:.1f}" width="{bw * 0.7:.1f}" height="{bh:.1f}" rx="2" style="fill:var(--accent)"><title>{label}: {v:,.0f}</title></rect>')
        if i % 5 == 0 or i == n - 1:
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{h - 6}" font-size="10" text-anchor="middle" style="fill:var(--muted)">{label[-2:]}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(parts)}</svg>'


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
class Db:
    """Small wrapper: the SQL keeps ? placeholders, which are converted to PostgreSQL's %s."""

    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        return self.conn.execute(sql.replace("?", "%s"), params)

    def commit(self):
        self.conn.commit()


def get_db():
    if "db" not in g:
        g.db = Db(psycopg.connect(DATABASE_URL, row_factory=dict_row))
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id BIGSERIAL PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE CHECK (position('@' IN email) > 1),
  password_hash TEXT NOT NULL,
  tz VARCHAR(64) NOT NULL DEFAULT 'Asia/Seoul',
  popup SMALLINT NOT NULL DEFAULT 1 CHECK (popup IN (0, 1))
);
CREATE TABLE IF NOT EXISTS accounts (
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  balance DOUBLE PRECISION NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, currency)
);
CREATE TABLE IF NOT EXISTS transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  type VARCHAR(10) NOT NULL CHECK (type IN ('income', 'expense')),
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  amount DOUBLE PRECISION NOT NULL CHECK (amount > 0),
  category VARCHAR(40) NOT NULL,
  note VARCHAR(120) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'UTC')
);
CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions (user_id, date);
CREATE INDEX IF NOT EXISTS idx_transactions_user_category ON transactions (user_id, category, currency);
CREATE TABLE IF NOT EXISTS budgets (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  month CHAR(7) NOT NULL CHECK (month ~ '^[0-9]{4}-[0-9]{2}$'),
  category VARCHAR(40) NOT NULL,
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  limit_amount DOUBLE PRECISION NOT NULL CHECK (limit_amount > 0),
  UNIQUE (user_id, month, category, currency)
);
CREATE TABLE IF NOT EXISTS transfers (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  mnt_amount DOUBLE PRECISION NOT NULL CHECK (mnt_amount > 0),
  rate DOUBLE PRECISION NOT NULL CHECK (rate > 0),
  krw_amount DOUBLE PRECISION NOT NULL CHECK (krw_amount > 0),
  note VARCHAR(120) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'UTC')
);
CREATE TABLE IF NOT EXISTS custom_categories (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name VARCHAR(40) NOT NULL,
  UNIQUE (user_id, name)
);
"""


class InsufficientBalance(Exception):
    pass


MAX_RETRIES = 3


def ensure_account(db, uid, currency):
    db.execute("INSERT INTO accounts (user_id, currency) VALUES (?,?) ON CONFLICT (user_id, currency) DO NOTHING",
               (uid, currency))


def move_money(uid, date, mnt, rate, note, fail_after=None):
    """Move MNT to KRW as one transaction. Retries if PostgreSQL reports a deadlock."""
    krw = round(mnt * rate, 2)
    for attempt in range(MAX_RETRIES):
        conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        db = Db(conn)
        try:
            # Both accounts are always locked in the same order (KRW, then MNT),
            # so two transfers can never wait on each other in a cycle.
            for cur_code, delta in sorted([("KRW", krw), ("MNT", -mnt)]):
                ensure_account(db, uid, cur_code)
                if delta < 0:
                    # Conditional update: it only succeeds when the balance covers the amount.
                    row = db.execute("""UPDATE accounts SET balance = balance + ?
                                        WHERE user_id=? AND currency=? AND balance >= ?
                                        RETURNING balance""", (delta, uid, cur_code, -delta)).fetchone()
                    if row is None:
                        raise InsufficientBalance()
                else:
                    db.execute("UPDATE accounts SET balance = balance + ? WHERE user_id=? AND currency=?",
                               (delta, uid, cur_code))
                if fail_after == cur_code:
                    raise RuntimeError("simulated interruption")
            db.execute("""INSERT INTO transfers (user_id, date, mnt_amount, rate, krw_amount, note, created_at)
                          VALUES (?,?,?,?,?,?,?)""", (uid, date, mnt, rate, krw, note, utc_now_iso()))
            conn.commit()
            return
        except psycopg.errors.DeadlockDetected:
            conn.rollback()
            if attempt == MAX_RETRIES - 1:
                raise
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute(SCHEMA)


init_db()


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
                cur = db.execute("INSERT INTO users (email, password_hash) VALUES (?,?) RETURNING id",
                                 (email, generate_password_hash(pw)))
                session["uid"] = cur.fetchone()["id"]
                db.commit()
                return redirect(url_for("dashboard"))
            except psycopg.errors.UniqueViolation:
                db.conn.rollback()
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
    cur = request.args.get("cur", "KRW")
    if cur not in CURRENCIES:
        cur = "KRW"
    chart = request.args.get("chart", "pie")
    if chart not in ("pie", "donut", "bar"):
        chart = "pie"

    txs = db.execute("""SELECT * FROM transactions WHERE user_id=? AND date>=? AND date<?
                        ORDER BY date DESC, id DESC""", (user["id"], start, end)).fetchall()
    totals = {c: {"inc": 0.0, "exp": 0.0} for c in CURRENCIES}
    by_cat, by_day = {}, {}
    for tx in txs:
        totals[tx["currency"]]["inc" if tx["type"] == "income" else "exp"] += tx["amount"]
        if tx["type"] == "expense" and tx["currency"] == cur:
            by_cat[tx["category"]] = by_cat.get(tx["category"], 0) + tx["amount"]
            by_day[str(tx["date"])] = by_day.get(str(tx["date"]), 0) + tx["amount"]

    pie_items = sorted(by_cat.items(), key=lambda x: -x[1])
    pie_total = sum(v for _, v in pie_items)
    pie = chart_svg([(cat_label(c), v) for c, v in pie_items], chart)
    legend = [{"label": cat_label(c), "value": v, "pct": round(v / pie_total * 100),
               "color": PALETTE[i % len(PALETTE)]} for i, (c, v) in enumerate(pie_items)]

    days = []
    d, e_date = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while d < e_date:
        days.append((d.isoformat(), by_day.get(d.isoformat(), 0)))
        d += dt.timedelta(days=1)
    daily = daily_svg(days)

    budgets = []
    for b in db.execute("SELECT * FROM budgets WHERE user_id=? AND month=? ORDER BY category",
                        (user["id"], month)).fetchall():
        spent = db.execute("""SELECT COALESCE(SUM(amount),0)::float8 AS spent FROM transactions
                              WHERE user_id=? AND type='expense' AND category=? AND currency=?
                              AND date>=? AND date<?""",
                           (user["id"], b["category"], b["currency"], start, end)).fetchone()["spent"]
        pct = spent / b["limit_amount"] * 100 if b["limit_amount"] else 0
        budgets.append({**dict(b), "spent": spent, "pct": round(pct)})
    over_count = sum(1 for b in budgets if b["pct"] >= 100)

    transfers = db.execute("""SELECT * FROM transfers WHERE user_id=? AND date>=? AND date<?
                              ORDER BY date DESC, id DESC""", (user["id"], start, end)).fetchall()

    fx_from = request.args.get("from", "USD")
    fx_to = request.args.get("to", "KRW")
    if fx_from not in CURRENCIES:
        fx_from = "USD"
    if fx_to not in CURRENCIES:
        fx_to = "KRW"
    try:
        fx_amount = max(float(request.args.get("amount", 1)), 0.0)
    except ValueError:
        fx_amount = 1.0

    rates, fetched_at = live_rates("USD") or (None, None)

    def usd_rate(code):
        return 1.0 if code == "USD" else (rates or {}).get(code)

    fx_pair = fx_result = None
    if usd_rate(fx_from) and usd_rate(fx_to):
        fx_pair = usd_rate(fx_to) / usd_rate(fx_from)
        fx_result = fx_amount * fx_pair
    rates_at = (dt.datetime.fromtimestamp(fetched_at, ZoneInfo(current_tz())).strftime("%Y-%m-%d %H:%M")
                if fetched_at else "")
    if fetched_at:
        # Tell this visitor once when the rates have been refreshed.
        seen = dict(session.get("rates_seen", {}))
        if fetched_at > seen.get("USD", 0):
            seen["USD"] = fetched_at
            session["rates_seen"] = seen
            flash(f"{t('rates_refreshed')}: {rates_at}")

    return render_template_string(DASHBOARD, title=t("dashboard"), user=user, month=month,
                                  currencies=CURRENCIES, categories=all_categories(), totals=totals,
                                  budgets=budgets, txs=txs, transfers=transfers, cur=cur, chart=chart,
                                  pie=pie, legend=legend, daily=daily, over_count=over_count, fx_from=fx_from, fx_to=fx_to, fx_amount=fx_amount,
                                  fx_pair=fx_pair, fx_result=fx_result, rates_at=rates_at)


@app.post("/transactions")
@login_required
def add_tx():
    f = request.form
    db = get_db()
    try:
        date = dt.date.fromisoformat(f["date"]).isoformat()
        amount = float(f["amount"])
        category = f["category"].strip()
        custom = f.get("custom_category", "").strip()[:40]
        if category == "Other" and custom:
            category = custom
            db.execute("INSERT INTO custom_categories (user_id, name) VALUES (?,?) ON CONFLICT (user_id, name) DO NOTHING",
                       (session["uid"], custom))
        if amount <= 0 or f["type"] not in ("income", "expense") \
           or f["currency"] not in CURRENCIES or category not in all_categories():
            raise ValueError
    except (KeyError, ValueError):
        flash(t("err_tx"))
        return redirect(url_for("dashboard"))
    uid, currency = session["uid"], f["currency"]
    delta = amount if f["type"] == "income" else -amount
    try:
        db.execute("""INSERT INTO transactions (user_id, date, type, currency, amount, category, note, created_at)
                      VALUES (?,?,?,?,?,?,?,?)""",
                   (uid, date, f["type"], currency, amount, category,
                    f.get("note", "").strip()[:120], utc_now_iso()))
        ensure_account(db, uid, currency)
        db.execute("UPDATE accounts SET balance = balance + ? WHERE user_id=? AND currency=?",
                   (delta, uid, currency))
        db.commit()
    except Exception:
        db.conn.rollback()
        raise
    return redirect(url_for("dashboard", month=date[:7]))


@app.post("/transactions/<int:tx_id>/delete")
@login_required
def delete_tx(tx_id):
    db = get_db()
    uid = session["uid"]
    try:
        row = db.execute("DELETE FROM transactions WHERE id=? AND user_id=? RETURNING type, currency, amount",
                         (tx_id, uid)).fetchone()
        if row is not None:
            delta = -row["amount"] if row["type"] == "income" else row["amount"]
            ensure_account(db, uid, row["currency"])
            db.execute("UPDATE accounts SET balance = balance + ? WHERE user_id=? AND currency=?",
                       (delta, uid, row["currency"]))
        db.commit()
    except Exception:
        db.conn.rollback()
        raise
    return redirect(url_for("dashboard"))


@app.post("/budgets")
@login_required
def save_budget():
    f = request.form
    try:
        month = f["month"]
        month_bounds(month)
        limit = float(f["limit_amount"])
        if limit <= 0 or f["category"] not in all_categories() or f["currency"] not in CURRENCIES:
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
    try:
        move_money(session["uid"], date, mnt, rate, f.get("note", "").strip()[:120])
        flash(t("transfer_saved"))
    except InsufficientBalance:
        flash(t("err_balance"))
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


def cat_label(c):
    key = "cat_" + c
    return t(key) if key in TR["en"] else c


def all_categories():
    if "uid" not in session:
        return CATEGORIES
    rows = get_db().execute("SELECT name FROM custom_categories WHERE user_id=? ORDER BY name",
                            (session["uid"],)).fetchall()
    return CATEGORIES + [r["name"] for r in rows if r["name"] not in CATEGORIES]


def current_theme():
    return session.get("theme", "dark")


@app.post("/theme")
def set_theme():
    value = request.form.get("theme", "light")
    session["theme"] = value if value in ("light", "dark") else "light"
    return redirect(url_for("settings"))


app.jinja_env.globals["cat_label"] = cat_label
def me_email():
    u = current_user()
    return u["email"] if u else ""


app.jinja_env.globals["theme"] = current_theme
app.jinja_env.globals["me_email"] = me_email
app.jinja_env.globals["me_initial"] = lambda: (me_email()[:1] or "?").upper()


def popup_enabled():
    if "uid" in session:
        u = current_user()
        if u is not None:
            return bool(u["popup"])
    return session.get("popup", True)


def popup_content():
    # Shown once per browser session, on the first page the visitor opens.
    if session.get("popup_seen"):
        return None
    session["popup_seen"] = True
    if not popup_enabled():
        return None
    return (random.choice(TIPS), random.choice(QUOTES))


_rate_cache = {}


def live_rates(base):
    now = time.time()
    hit = _rate_cache.get(base)
    if hit and now - hit[1] < 3600:
        return hit
    try:
        with urllib.request.urlopen(f"https://open.er-api.com/v6/latest/{base}", timeout=8) as r:
            data = json.load(r)
        if data.get("result") == "success":
            hit = (data["rates"], now)
            _rate_cache[base] = hit
    except Exception:
        pass
    return hit


@app.post("/popup")
def set_popup():
    on = request.form.get("popup") == "on"
    session["popup"] = on
    if "uid" in session:
        db = get_db()
        db.execute("UPDATE users SET popup=? WHERE id=?", (1 if on else 0, session["uid"]))
        db.commit()
    flash(t("popup_saved"))
    return redirect(url_for("settings"))


app.jinja_env.globals["popup_content"] = popup_content
app.jinja_env.globals["popup_on"] = popup_enabled
app.jinja_env.globals["cur_label"] = cur_label


if __name__ == "__main__":
    app.run(debug=False)
