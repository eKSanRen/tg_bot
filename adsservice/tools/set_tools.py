from datetime import datetime, timedelta

def get_new_camp_name(agent_code, channel_code, operator_code, index):
    """
    生产系列名字
    zz_as2015_et122707_030801_asch
    :param agent_code:
    :param channel_code:
    :param operator_code:
    :return:
    """
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    # 格式化输出
    current_date = tomorrow.strftime("%m%d")

    formatted_index = f"{index:02d}"  # 使用格式化字符串确保两位数

    return f'{operator_code}_{channel_code}_"户名"_{current_date}{formatted_index}_asch'