# Telegram Shop Bot (sample)

A clean, minimal Telegram shop bot in Python: product catalog, cart,
checkout flow and an admin notification on every new order.
Built as a public sample of the kind of shop bots I deliver for clients
(production version with Mini App: [@telifyshopbot](https://t.me/telifyshopbot)).

## Features
- `/start` welcome + inline menu
- Browse categories and products with photos and prices
- Add to cart, change quantities, view cart total
- Checkout: name, phone, address → order summary
- Admin gets every order instantly in Telegram
- SQLite storage, no external database needed

## Run it
pip install -r requirements.txt
cp .env.example .env
python bot.py

## Stack
Python 3.11+, python-telegram-bot, SQLite.
