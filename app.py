import os

from flask import Flask, abort, jsonify, request

import desk2app

app = Flask(__name__)


def current_user():  # replace with your own auth (Flask-Login, a session...)
    return {"id": "demo-user", "name": "Demo user"}


@app.post("/desk2app/pair")
def pair():
    user = current_user()
    return desk2app.create_pairing(user["id"], user["name"])  # {"code", "url", "expiresAt"}


@app.post("/orders")
def create_order():
    order = request.get_json()  # save it in your database first
    desk2app.send_notification(
        userId=order["ownerId"],
        title=f"New order #{order['id']}",
        body=f"€{order['total']} from {order['customer']}",
        deepLink=f"/orders/{order['id']}",
        dedupeKey=f"order-{order['id']}",
    )
    return {"ok": True}


@app.post("/quotes/<quote_id>/send")
def send_quote(quote_id):
    approval = desk2app.request_approval(
        userId=current_user()["id"],
        title=f"Send quote {quote_id}?",
        body="€1,250 excl. VAT to Acme BV",
        deepLink=f"/quotes/{quote_id}",
    )
    return {"approvalId": approval["id"]}  # save it with the quote


@app.post("/desk2app/webhook")
def webhook():
    raw = request.get_data()  # the raw body, before any JSON parsing
    try:
        event = desk2app.verify_webhook(raw, request.headers.get("desk2app-signature", ""), os.environ["DESK2APP_WEBHOOK_SECRET"])
    except ValueError:
        abort(400, "Invalid signature")
    if event["type"] == "approval.decided" and event["data"]["decision"] == "approve":
        print("approved", event["data"]["approvalId"], flush=True)  # send the quote
    return {"ok": True}


@app.errorhandler(desk2app.Desk2AppError)
def desk2app_error(e):
    return jsonify(error=e.code), 502
