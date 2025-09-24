import os
import time
from flask import Flask, jsonify
from binance.client import Client
from binance.enums import *

# Leer credenciales desde variables de entorno
API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_API_SECRET")

client = Client(API_KEY, API_SECRET)

app = Flask(__name__)

PAIR = "LINEAUSDT"
TRADE_AMOUNT = 20  # monto fijo en USDT para cada trade
PRICE_CHANGE = 0.01  # 1% de movimiento para vender/comprar


def get_price():
    ticker = client.get_symbol_ticker(symbol=PAIR)
    return float(ticker["price"])


def place_order(side, quantity, price=None):
    try:
        order = client.create_order(
            symbol=PAIR,
            side=side,
            type=ORDER_TYPE_MARKET,
            quantity=quantity
        )
        return order
    except Exception as e:
        return {"error": str(e)}


@app.route("/")
def index():
    return jsonify({"status": "Bot running", "pair": PAIR})


@app.route("/trade")
def trade():
    try:
        price = get_price()
        balance = float(client.get_asset_balance(asset="USDT")["free"])
        token_balance = float(client.get_asset_balance(asset="LINEA")["free"])

        # Estrategia simple: vender si subió 1%, comprar si bajó 1%
        reference_price = float(os.getenv("REFERENCE_PRICE", price))
        os.environ["REFERENCE_PRICE"] = str(price)

        msg = {"current_price": price, "reference_price": reference_price}

        if price >= reference_price * (1 + PRICE_CHANGE) and token_balance > 1:
            qty = round(token_balance * 0.5, 2)  # vender 50%
            result = place_order(SIDE_SELL, qty)
            msg["action"] = f"SELL {qty} LINEA"
            msg["order"] = result

        elif price <= reference_price * (1 - PRICE_CHANGE) and balance >= TRADE_AMOUNT:
            qty = round(TRADE_AMOUNT / price, 2)
            result = place_order(SIDE_BUY, qty)
            msg["action"] = f"BUY {qty} LINEA"
            msg["order"] = result

        else:
            msg["action"] = "HOLD"

        return jsonify(msg)

    except Exception as e:
        return jsonify({"error": str(e)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
