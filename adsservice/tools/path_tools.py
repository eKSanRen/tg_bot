import os

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


# 获取甲方代号的文件夹
def get_agent_dir(agent_code):
    return os.path.join(project_root, "config", "agent", agent_code)

# 获取时报的文件夹
def get_hourly_report_dir(agent_code):
    return os.path.join(project_root, "uploaded_tables", agent_code, 'hourly')

# 获取时报日报对应的存储目录
def get_upload_report_dir(report_type, agent_code, channel_code, current_date, stage_result):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, report_type, channel_code, current_date, stage_result)
    return save_directory

# 获取指定某天的时报数据存储目录
def get_hourly_upload_report_dir_by_date(agent_code, channel_code, current_date):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'hourly', channel_code, current_date)
    return save_directory

# 获取时报对应的存储目录
def get_hourly_upload_report_dir(agent_code, channel_code, current_date, stage_result):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'hourly', channel_code, current_date, stage_result)
    return save_directory

# 获取时报对应的总结的平台数据报表
def get_hourly_upload_delivery_report_summary_file_dir(agent_code, channel_code, current_date):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'hourly', channel_code, current_date, 'summary', 'delivery.csv')
    return save_directory

# 获取日报对应的存储目录
def get_daily_upload_report_dir(agent_code, channel_code, current_date):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'dayly', channel_code, current_date)
    return save_directory

# 获取日报对应的汇总存储目录
def get_daily_upload_report_summary_dir(agent_code, channel_code):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'dayly', channel_code, 'summary')
    return save_directory

# 获取日报对应的汇总存储文件
def get_daily_upload_report_summary_file_dir(agent_code, channel_code):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'dayly', channel_code, 'summary', 'summary.csv')
    return save_directory

# 获取日报对应的代理线存储目录
def get_channel_daily_date_dir(agent_code, channel_code, current_date):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'dayly', channel_code, current_date)
    return save_directory

# 获取日报对应的线的路径
def get_channel_daily_parent_dir(agent_code, channel_code):
    save_directory = os.path.join(project_root, "uploaded_tables", agent_code, 'dayly', channel_code)
    return save_directory

# 获取组配置文件路径
def get_set_config_path(isold=True):
    s = 'set_config.csv'
    if isold:
        s = 'set_config_old.csv'
    path = os.path.join("config", 'ad', s)
    return path

#### 素材相关文件路径获取
from datetime import datetime, timedelta
def get_previous_date(current_date, days_back):
    """计算指定天数前的日期"""
    return (datetime.strptime(current_date, '%Y_%m_%d') - timedelta(days=days_back)).strftime('%Y_%m_%d')

current_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.abspath(os.path.join(current_dir, '..'))
data_dir = os.path.abspath(os.path.join(project_dir, 'data'))
def get_pvs_one_statistics_path(agent_code, channel_code, current_date, max_days_back=0):
    """
    获取 PVS 统计数据的文件路径。

    参数:
        agent_code: 代理代码
        channel_code: 渠道代码
        current_date: 当前日期（格式为 'YYYY-MM-DD'）
        max_days_back: 最大向前查找的天数，默认为0（不向前查找）

    返回:
        如果找到有效路径，返回路径；否则返回 None
    """
    for days_back in range(max_days_back + 1):  # 包括当天和向前 max_days_back 天
        target_date = get_previous_date(current_date, days_back)
        save_directory = os.path.join(data_dir, "pvs", agent_code, channel_code, target_date, 'pvs_sts.csv')

        # 检查文件是否存在
        if os.path.exists(save_directory):
            return save_directory

    # 若未找到有效路径，返回 None
    return None

def get_pvs_global_statistics_path(agent_code, current_date, max_days_back=0):
    """
    获取素材统计的数据存储地址

    :param agent_code:
    :param current_date:
    :param max_days_back:
    :return:
    """
    for days_back in range(max_days_back + 1):  # 包括当天和向前 max_days_back 天
        target_date = get_previous_date(current_date, days_back)
        save_directory = os.path.join(data_dir, "pvs", agent_code, 'global', target_date, 'pvs_sts.csv')

        # 检查文件是否存在
        if os.path.exists(save_directory):
            return save_directory

        # 若未找到有效路径，返回 None
    return None


def get_pvs_one_statistics_save_path(agent_code, channel_code, current_date):
    """
    获取素材统计的数据存储地址

    :param agent_code:
    :param current_date:
    :param max_days_back:
    :return:
    """
    save_directory = os.path.join("data", "pvs", agent_code, channel_code, current_date, 'pvs_sts.csv')
    if save_directory is not None:
        folder = os.path.dirname(save_directory)
        if not os.path.exists(folder):
            os.makedirs(folder)

    return save_directory

def get_pvs_global_statistics_save_path(agent_code, current_date):
    """
    获取素材统计的数据存储地址

    :param agent_code:
    :param current_date:
    :param max_days_back:
    :return:
    """
    save_directory = os.path.join("data", "pvs", agent_code, 'global', current_date, 'pvs_sts.csv')
    if save_directory is not None:
        folder = os.path.dirname(save_directory)
        if not os.path.exists(folder):
            os.makedirs(folder)

    return save_directory



