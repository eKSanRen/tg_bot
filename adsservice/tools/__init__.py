from const import *
from .ads_time import *
from .trans_time import *
from .data_count import *
from .file_tools import *
from .path_tools import *
from .small_count import *
from .set_tools import *
from .dynamic import *
from .db_post import *
from .zthread import *


def clean_func(df):
    # 统一命名转换
    df.rename(columns=FB_EN_CN_MAP, inplace=True)
    return df

def pull_tag_func(df):
    # 是否拉取素材标签
    df[AD_TAG] = df[FB_COLUMNS_AD_NAME].apply(lambda x: get_tag_by_name(x))
    return df


def count_last_days(df):
    """计算广告持续天数"""
    # 确保日期列存在
    if FB_COLUMNS_DATA_TIME not in df.columns or FB_COLUMNS_CREATE_DATE not in df.columns:
        return 1

    # 将日期列转换为datetime类型
    df[FB_COLUMNS_DATA_TIME] = pd.to_datetime(df[FB_COLUMNS_DATA_TIME])
    df[FB_COLUMNS_CREATE_DATE] = pd.to_datetime(df[FB_COLUMNS_CREATE_DATE])

    # 计算持续天数
    # 如果两个日期是同一天，返回1
    # 否则返回两个日期之间的天数差
    def calculate_days(row):
        data_time = row[FB_COLUMNS_DATA_TIME]
        create_time = row[FB_COLUMNS_CREATE_DATE]

        # 如果任一日期为空，返回1
        if pd.isna(data_time) or pd.isna(create_time):
            return 1

        # 将时间部分去掉，只比较日期
        data_date = data_time.date()
        create_date = create_time.date()

        # 如果日期相同，返回1
        if data_date == create_date:
            return 1

        # 计算日期差
        days_diff = (data_date - create_date).days

        # 如果日期差为0或负数，返回1
        return max(1, days_diff)

    # 应用计算函数
    df[FB_LAST_DAYS] = df.apply(calculate_days, axis=1)

    return df

def get_last_days_delivery_data(agent_code, channel_code, days=2):
    """
    获取过去指定天数的面板数据，并合并。

    :param agent_code: 代理商代码
    :param channel_code: 渠道代码
    :param days: 需要获取的天数，默认为2天
    :return: 合并后的数据或 None（如果数据为空）
    """
    # 存储每天的数据
    daily_data_frames = []
    i = 1
    max_attempts = days  # 防止无限循环，例如最多尝试30倍的天数

    while len(daily_data_frames) < days and i <= max_attempts:
        date = get_last_date_time(d=i)
        daily_path = get_daily_upload_report_dir(agent_code, channel_code, date)
        daily_df = combine_csv(daily_path, 'delivery', clean_func, pull_tag_func)

        if daily_df is not None:
            # 过滤点击量大于20的记录
            filtered_df = daily_df[daily_df[FB_COLUMNS_LINK_CLICKS] > 20]
            if not filtered_df.empty:
                daily_data_frames.append(filtered_df)
        i += 1

    # 合并所有数据
    if not daily_data_frames:
        return None

    combine_last_delivery_df = pd.concat(daily_data_frames, ignore_index=True)

    # 进一步处理合并后的数据（根据需求取消注释）
    # last_set_config_delivery = sum_delivery_by_set_config(combine_last_delivery_df, get_set_config_path())
    return combine_last_delivery_df

# 获取过去x天的面板数据，再找到对应广告 / 组
def get_ad_by_last_delivery_data(last_delivery, agent_code, channel_code, set_id=None, ad_name=None, days=2):
    # last_delivery = get_last_days_delivery_data(agent_code, channel_code, days=days)
    if last_delivery is None:
        return None

    # 初始化布尔索引为全 True
    mask = pd.Series([True] * len(last_delivery))

    if set_id is not None:
        mask &= (last_delivery[FB_COLUMNS_SET_ID] == set_id)

    if set_id is not None:
        mask &= (last_delivery[FB_COLUMNS_AD_NAME] == ad_name)

    # 应用布尔索引筛选数据
    filtered_df = last_delivery[mask]
    return filtered_df

def get_general_lal_cost(agent_code, channel_code, date):
    """
    获取通投和类似受众分别的消耗
    :return:
    """
    df = combine_csv(get_channel_daily_date_dir(agent_code, channel_code, date), 'delivery', clean_func, pull_tag_func)
    if df is None:
        return 0

    # 筛选列 A 包含 "lal" 的行
    filtered_df = df[df[FB_COLUMNS_SET_NAME].str.contains("lal", na=False)]

    # 计算列 B 的总和
    total_sum = filtered_df[FB_COLUMNS_SPENT].sum()
    return total_sum


def calculate_ad_running_days(today_sum_df, last_sum_df):
    """
    计算广告运行天数。

    参数:
        today_sum_df (pd.DataFrame): 当天汇总数据，包含 [SET_ID, AD_NAME] 等字段。
        last_sum_df (pd.DataFrame): 历史汇总数据，包含 [SET_ID, AD_NAME, FB_COLUMNS_SPENT] 等字段。

    返回:
        pd.DataFrame: 更新后的 today_sum_df，新增一列 FB_RUNNING_DAYS 表示每个广告的运行天数。
    """

    if last_sum_df is not None:
        # 定义关键组合列
        key_columns = [FB_COLUMNS_SET_ID, FB_COLUMNS_AD_NAME]

        # 1. 标记有消耗的记录
        last_sum_df["HAS_SPENT"] = last_sum_df[FB_COLUMNS_SPENT] > 0

        # 2. 按照组合索引分组，统计 FB_COLUMNS_SPENT > 0 的次数
        running_days_summary = (
            last_sum_df
            .groupby(key_columns, as_index=False)["HAS_SPENT"]
            .sum()  # 统计每组中 HAS_SPENT 为 True 的次数
            .rename(columns={"HAS_SPENT": FB_RUNNING_DAYS})
        )

        for col in key_columns:
            today_sum_df[col] = today_sum_df[col].astype(str)
            running_days_summary[col] = running_days_summary[col].astype(str)

        # 3. 将 running_days_summary 的 FB_RUNNING_DAYS 列合并到 today_sum_df
        today_sum_df = pd.merge(
            today_sum_df,
            running_days_summary,
            on=key_columns,
            how="left"
        ).fillna({FB_RUNNING_DAYS: 0})  # 填充缺失值为0

    # 算上今天
    if FB_RUNNING_DAYS not in today_sum_df.columns:
        today_sum_df[FB_RUNNING_DAYS] = 0
    today_sum_df[FB_RUNNING_DAYS] = today_sum_df[FB_RUNNING_DAYS] + 1

    return today_sum_df