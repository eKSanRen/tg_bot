import traceback

from const import *
from bson.objectid import ObjectId
from db.clients import *

target_purpose = 'target_purpose'
target_cost = 'target_cost'
max_target_cost = 'max_target_cost'
auto_run = 'auto_run'
is_send = 'is_send'

def simulator_agent_config(agent_line_config):
    """
    模拟添加代理线信息

    :return:
    """
    # 处理小时节点
    agent_line_config['handle_hours'] = ['9', '12', '15', '18', '21', '0']          # 模拟处理小时
    agent_line_config['game_platform_max_cost'] = -1                                # 平台最高消耗上限
    agent_line_config['agent_line_max_cost'] = -1                                   # 代理线最高消耗上限
    # 训练天数（可按代理线配置覆盖）
    agent_line_config.setdefault('train_days', 5)
    return agent_line_config

def get_agent_line_config(game_platform, agent_line):
    """
    获取代理线配置
    """
    try:
        att_col = mongo_client.col("agent_line_config")
        query = {}
        query["agent_line"] = agent_line
        cursor = att_col.find(query)
        dl = cursor.to_list()
        if len(dl) > 0:
            return simulator_agent_config(dl[0])
        else:
            return None

    except Exception as e:
        print(f"获取代理线 {agent_line} 配置出错: {e}")
        traceback.print_exc()
        return None

def get_agent_line_kpi_list(game_platform, agent_line):
    """
    获取平台代理线的kpi规则列表
    :return:
    """
    kpi_list = []

    new_kpi = {
        '_id': ObjectId('68a994c54dc538ce951343f5'),
        'agent_line': 'jlgm001',
        'related_users': ['ly'],
        'target_event': '首充',
        'target_purpose': '成本',
        'package_type': 'web2app',
        'package_name': None,
        'package_url': None,
        'target_standard_value': 12,
        'target_tolerance_value': 15,
        'target_lost_percent': None,
        'target_lifetime_hour': None,
        'auto_run': True,
        'is_send': True,
        'check_hourly': None,
        'enabled': True,
        'create_time': '2025-08-23 10:15:33',
        'update_time': '2025-08-25 06:39:53',
        'created_by': 'jaylin',
        'is_deleted': False,
        'updated_by': 'zhanzhan',
        'handle_hours': ['9', '12', '15', '18', '21', '0'],
        'train_days': 5
    }
    kpi_list.append(new_kpi)

    new_kpi = {
        '_id': ObjectId('68a994c54dc538ce951343f6'),
        'agent_line': 'jlgm001',
        'related_users': ['ly'],
        'target_event': '购物',
        'target_purpose': '回收',
        'package_type': 'web2app',
        'package_name': None,
        'package_url': None,
        'target_standard_value': 0.3,
        'target_tolerance_value': 0.2,
        'target_lost_percent': None,
        'target_lifetime_hour': None,
        'auto_run': True,
        'is_send': True,
        'check_hourly': None,
        'enabled': True,
        'create_time': '2025-08-23 10:15:33',
        'update_time': '2025-08-25 06:39:53',
        'created_by': 'jaylin',
        'is_deleted': False,
        'updated_by': 'zhanzhan',
        'handle_hours': ['9', '12', '15', '18', '21', '0'],
        'train_days': 5
    }
    kpi_list.append(new_kpi)

    return kpi_list

def get_event_name_mapping(game_platform, agent_line, purpose_event_name_key):
    """
    获取对应的映射事件
    :return:
    """
    # event_dict = get_agent_line_event_config(game_platform, agent_line)
    # return event_dict.get(purpose_event_name, purpose_event_name)

    if 'first' == purpose_event_name_key:
        return FB_COLUMNS_PURCHASE
    elif 'roas' == purpose_event_name_key:
        return FB_COLUMNS_PURCHASE_VALUE