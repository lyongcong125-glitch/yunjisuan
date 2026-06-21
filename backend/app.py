from flask import Flask, jsonify, request
import redis
import os
import platform

app = Flask(__name__)

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = os.getenv('REDIS_PORT', '6379')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

r = redis.Redis(
    host=REDIS_HOST,
    port=int(REDIS_PORT),
    password=REDIS_PASSWORD or None,
    decode_responses=True
)


@app.route('/api/ping')
def ping():
    redis_status = "disconnected"
    try:
        if r.ping():
            redis_status = "connected"
    except redis.ConnectionError:
        pass
    return jsonify({
        "status": "ok",
        "redis": redis_status,
        "student": "2023112470_刘永聪",
    })


@app.route('/api/info')
def info():
    """返回系统信息"""
    return jsonify({
        "hostname": platform.node(),
        "python_version": platform.python_version(),
        "student": "2023112470_刘永聪",
    })


@app.route('/')
def home():
    return "<h1>云计算技术课程设计 - 刘永聪</h1><p>Flask Backend Running</p>"


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
