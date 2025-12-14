from flask import Blueprint, request, jsonify
import asyncio
import logging
from service import *

process_bp = Blueprint("process_api", __name__)

def api_response(data=None, code=0, message="Success", http_status=200):
    return jsonify({"data": data, "code": code, "message": message}), http_status

def err_response(data=None, code=400, message="Error", http_status=400):
    return jsonify({"data": data, "code": code, "message": message}), http_status

# 添加全局线程池
from concurrent.futures import ThreadPoolExecutor
background_executor = ThreadPoolExecutor(max_workers=10)  # 限制最大线程数

@process_bp.route("/hourly_report", methods=["POST"])
def hourly_report():
    data = request.get_json()
    keys = [
        "day",
        "hour",
        "game_platform",
        "agent_line",
        "registrations",
        "first_recharge_amount",
        "first_recharge_users",
    ]
    params = (data.get(key) for key in keys)
    (
        day,
        hour,
        game_platform,
        agent_line,
        registrations,
        first_recharge_amount,
        first_recharge_users,
    ) = params
    if not all(params):
        return err_response(message="所有参数都必须提供")

    classify_service = AdClassifyService()
    camp_labels = classify_service.go(
        game_platform,
        agent_line,
        registrations,
        first_recharge_users,
        first_recharge_amount,
        day=day,
        hour=hour
    )

    return api_response(message="")

@process_bp.route("/hourly_report_test", methods=["POST"])
def hourly_report_test():
    data = request.get_json()
    keys = [
        "day",
        "hour",
        "game_platform",
        "agent_line",
        "registrations",
        "first_recharge_amount",
        "first_recharge_users",
    ]
    params = (data.get(key) for key in keys)
    (
        day,
        hour,
        game_platform,
        agent_line,
        registrations,
        first_recharge_amount,
        first_recharge_users,
    ) = params
    if not all(params):
        return err_response(message="所有参数都必须提供")

    ad_service = AdControlServiceTest()
    pack = ad_service.go(
        game_platform,
        agent_line,
        registrations,
        first_recharge_users,
        first_recharge_amount,
        day=day,
        hour=hour
    )

    if not pack:
        return api_response(message="没有数据", code=404)

    return api_response(data=pack)