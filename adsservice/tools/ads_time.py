from datetime import datetime, timedelta, timezone
import uuid
import pandas as pd
import pytz

from const import FB_COLUMNS_DATA_TIME


def generate_unique_code(length=6):
    # 生成一个 UUID
    unique_id = uuid.uuid4()
    # 将 UUID 转换为整数并截取前 6 位
    code = int(str(int(unique_id))[:length])
    return code


def get_last_date_time2(d=1):
    # 获取当前时间
    now = datetime.now()
    # 减去一天，得到昨天的时间
    yesterday = now - timedelta(days=d)
    # 格式化输出昨天的日期
    yesterday_date = yesterday.strftime("%Y-%m-%d")
    return yesterday_date


def get_last_date_time(d=1):
    # 获取当前时间
    now = datetime.now()
    # 减去一天，得到昨天的时间
    yesterday = now - timedelta(days=d)
    # 格式化输出昨天的日期
    yesterday_date = yesterday.strftime("%Y_%m_%d")
    return yesterday_date

def get_last_date_str(target_date_str=None, d=1):
    """
    获取目标日期的前一天日期字符串
    :param target_date_str:
    :param d:
    :return:
    """
    target_dt = pd.to_datetime(target_date_str)

    # 2. 计算 next_date
    next_date_dt = target_dt + timedelta(days=d)

    # 3. 格式化日期，确保格式匹配
    next_date_str = next_date_dt.strftime('%Y-%m-%d')
    return next_date_str

# 获取过去x天的日期列表
def get_last_xday_date_time(days):
    # 获取当前时间
    days = days + 1
    now = datetime.now()
    ds = []
    for i in range(1, days):
        # 减去一天，得到昨天的时间
        yesterday = now - timedelta(days=i)
        # 格式化输出昨天的日期
        yesterday_date = yesterday.strftime("%Y_%m_%d")
        ds.append(yesterday_date)

    return ds


def get_date_time(format='%Y_%m_%d'):
    # 获取当前日期
    now = datetime.now()
    # 格式化输出
    current_date = now.strftime(format)
    return current_date


def get_date_time_with_timezone(timezone_str='Asia/Shanghai', format='%Y-%m-%d'):
    """
    获取指定时区的当前日期
    参数:
        timezone_str: 时区字符串，默认为中国时区 'Asia/Shanghai'
                     常用时区：
                     - 'Asia/Shanghai': 中国时区 (UTC+8)
                     - 'UTC': 协调世界时
                     - 'US/Eastern': 美国东部时区
                     - 'Europe/London': 英国时区
                     - 'Asia/Tokyo': 日本时区 (UTC+9)
                     - 'US/Pacific': 美国太平洋时区
                     - 或者使用UTC偏移格式如: 'UTC+8', 'UTC-5'
    返回:
        字符串格式的日期 'YYYY-MM-DD'
    """
    # 使用pytz库处理时区
    try:
        tz = pytz.timezone(timezone_str)
        now = datetime.now(tz)
        current_date = now.strftime(format)
        return current_date
    except pytz.exceptions.UnknownTimeZoneError:
        print(f"警告: 未知时区 '{timezone_str}'，使用默认中国时区")
        tz = pytz.timezone('Asia/Shanghai')
        now = datetime.now(tz)
        current_date = now.strftime(format)
        return current_date
    except Exception as e:
        print(f"获取时区时间失败: {e}，使用系统本地时间")
        now = datetime.now()
        current_date = now.strftime(format)
        return current_date


def get_cur_hour_stage():
    # 获取当前小时所属时报阶段
    now = datetime.now()
    # 获取当前时间的时分
    current_time = now.strftime("%H%M")
    # 获取当前小时数
    current_hour = int(current_time[:2])
    # 计算所在的3小时阶段
    stage = current_hour // 3 * 3
    # 格式化输出
    stage_result = f"{stage:02d}_00"
    return stage_result


def get_cur_hour_stage3():
    # 获取当前时间
    now = datetime.now()

    # 遍历所有上传时间节点（每3小时一个节点）
    for hour in range(0, 24, 3):
        # 构造当前时间节点的开始时间和结束时间
        upload_time = datetime(now.year, now.month, now.day, hour, 0)
        start_time = upload_time - timedelta(minutes=120)  # 节点前30分钟
        end_time = upload_time + timedelta(minutes=120)  # 节点后30分钟

        # 判断当前时间是否在该节点的前后半小时范围内
        if start_time <= now <= end_time:
            # 返回格式化的节点时间
            return f"{hour:02d}_00"

    # 如果不在任何节点的前后半小时范围内，返回 None
    return None


def get_cur_hour_stage2():
    # 获取当前时间
    now = datetime.now()
    # 格式化时间为"时分"，且不包含空格或符号
    current_time = now.strftime("%H%M")
    return current_time


def days_until_today(date_str):
    """
    计算给定日期到今天的天数差。

    :param date_str: 字符串形式的日期，格式为 'YYYYMMDD'。
    :return: 从今天到给定日期的天数差（整数）。
    """
    # 将输入字符串解析为日期对象
    target_date = datetime.strptime(date_str, '%Y%m%d')

    # 获取今天的日期
    today = datetime.today()

    # 计算天数差
    delta = today - target_date

    # 返回天数差（整数）
    return delta.days


def trans_turnning_time(df, turnning_time_col=FB_COLUMNS_DATA_TIME, change_origin: bool = False):
    """
    转点时间转换
        若是某一天的0时，则变为前一天日期的24时
    :param df: 输入DataFrame
    :param turnning_time_col: 时间列名（默认使用 FB_COLUMNS_DATA_TIME）
    :param change_origin: 是否直接修改原时间列（将 xx 日的 00:00:00 近似改为 (xx-1) 日的 24:00:00）。
                           说明：pandas 不支持 24:00:00 表示法，这里用上一日的 23:59:59 近似表示。
    """
    if turnning_time_col not in df.columns:
        return df

    df['day'] = df[turnning_time_col].dt.date
    df['hour'] = df[turnning_time_col].dt.hour

    # 处理0点数据
    mask_0 = df['hour'] == 0
    df.loc[mask_0, 'hour'] = 24
    df.loc[mask_0, 'day'] = (df.loc[mask_0, turnning_time_col] - pd.Timedelta(days=1)).dt.date
    # 其余时间
    df.loc[~mask_0, 'day'] = df.loc[~mask_0, turnning_time_col].dt.date

    # 可选：近似修改原时间列为“上一日 24:00:00”（用上一日的 23:59:59 表示）
    if change_origin and mask_0.any():
        df.loc[mask_0, turnning_time_col] = df.loc[mask_0, turnning_time_col] - pd.Timedelta(seconds=1)
    return df
