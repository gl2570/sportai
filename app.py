from flask import Flask, request, jsonify, render_template, render_template_string
import stripe
import json
import pymysql
from datetime import datetime

app = Flask(__name__)

# Stripe 配置
stripe.api_key = ""
webhook_secret = ""

app.debug = True
YOUR_DOMAIN = ""

# ======================
# MySQL 数据库配置
# ======================
DB_CONFIG = {
    "host": "localhost",
    "port": 3306, 
    "user": "aisport",
    "password": "123456",
    "database": "aisport",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# ======================
# 初始化数据库表（自动创建）
# ======================
def init_db():
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    # 创建用户余额表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(255) NOT NULL UNIQUE,
            balance DECIMAL(10,2) DEFAULT 0.00,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    ''')
    conn.commit()
    cursor.close()
    conn.close()

# 初始化表
init_db()

# ======================
# 数据库工具函数
# ======================
def get_user_by_email(email):
    """根据邮箱查询用户"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def create_user(email, balance=0.00):
    """创建新用户"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (email, balance) VALUES (%s, %s)",
        (email, balance)
    )
    conn.commit()
    cursor.close()
    conn.close()

def update_user_balance(email, amount):
    """增加用户余额（充值用）"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET balance = balance + %s WHERE email = %s",
        (amount, email)
    )
    conn.commit()
    cursor.close()
    conn.close()

def set_user_balance(email, amount):
    """直接设置用户余额（后台更新用）"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET balance = %s WHERE email = %s",
        (amount, email)
    )
    conn.commit()
    cursor.close()
    conn.close()

# ======================
# 路由
# ======================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/play')
def play():
    return render_template('play.html')

# 创建充值订单
@app.route("/create-checkout-session", methods=["POST"])
def create_checkout_session():
    data = request.json
    user_id = data["user_id"]
    amount = data["amount"]
    print(f"创建订单: {user_id}, 金额: {amount}")
    
    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        mode="payment",
        line_items=[{
            "price_data": {
                "currency": "usd",
                "product_data": {
                    "name": "Account Recharge",
                },
                "unit_amount": int(amount) * 100,
            },
            "quantity": 1,
        }],
        metadata={
            "user_id": user_id,
            "recharge_amount": amount
        },
        success_url=YOUR_DOMAIN + "/success",
        cancel_url=YOUR_DOMAIN + "/cancel",
    )
    return jsonify({"id": session.id})

# Webhook 充值到账
@app.route("/webhook", methods=["POST"])
def webhook():
    payload = request.data
    sig = request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(payload, sig, webhook_secret)
    except Exception as e:
        print("\n===== Webhook 报错 =====")
        print("错误:", str(e))
        return "Webhook Error", 400

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_email = session["metadata"]["user_id"]
        amount = float(session["metadata"]["recharge_amount"])

        print(f"充值：{user_email} 金额：{amount}")

        # 查询用户
        user = get_user_by_email(user_email)
        if not user:
            create_user(user_email, 0)  # 不存在则创建

        # 增加余额
        update_user_balance(user_email, amount)
        new_balance = get_user_by_email(user_email)["balance"]
        print(f"充值成功！当前余额：{new_balance}")

    return "", 200

# 手动更新余额
@app.route("/update_balance", methods=["POST"])
def update_balance():
    data = request.json
    email = data.get("email", "").strip()
    amount = data.get("amount")

    if not email:
        return jsonify({"code": 400, "msg": "请传入邮箱"}), 400
    if amount is None:
        return jsonify({"code": 400, "msg": "请传入更新金额"}), 400

    try:
        amount = float(amount)
    except:
        return jsonify({"code": 400, "msg": "金额必须是有效数字"}), 400

    user = get_user_by_email(email)
    if not user:
        return jsonify({"code": 404, "msg": "该邮箱不存在"}), 404

    set_user_balance(email, amount)
    return jsonify({
        "code": 200,
        "msg": "余额更新成功",
        "email": email,
        "new_balance": amount
    })

# 查询余额
@app.route("/get_balance", methods=["POST"])
def get_balance():
    data = request.json
    email = data.get("email", "").strip()

    if not email:
        return jsonify({"code": 400, "msg": "请传入邮箱"}), 400

    user = get_user_by_email(email)
    if user:
        return jsonify({
            "code": 200,
            "msg": "查询成功",
            "email": email,
            "balance": float(user["balance"])
        })

    # 不存在则创建
    create_user(email, 0)
    return jsonify({
        "code": 200,
        "msg": "用户不存在，已创建",
        "email": email,
        "balance": 0
    })

@app.route("/success")
def success():
    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <meta http-equiv="refresh" content="3; url=/">
            <title>success</title>
        </head>
        <body style="text-align:center; margin-top:50px; font-size:20px;">
            success <br>3s back to homepage...
        </body>
        </html>
    ''')

@app.route("/cancel")
def cancel():
    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <meta http-equiv="refresh" content="3; url=/">
            <title>cancel</title>
        </head>
        <body style="text-align:center; margin-top:50px; font-size:20px;">
            cancel ❌<br>back to homepage...
        </body>
        </html>
    ''')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)