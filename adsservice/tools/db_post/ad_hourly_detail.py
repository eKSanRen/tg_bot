import traceback
from traceback import print_stack

from db.clients import mysql_client
from const import *
from tools import *
import pandas as pd


def get_fb_summary_data(agent_code, channel_code):
    """
    获取汇总数据, 以日期区分
    """
    query = f"""
        SELECT date as day_date, sum(amount_spent) as amount_spent, sum(clicks_all) as clicks_all, sum(complete_registration) as complete_registration, sum(purchases) as purchases 
        FROM ad_hourly_detail
        WHERE agent_line = '{channel_code}'
        AND game_platform = '{agent_code}'
        AND level = '{LEVEL_CAMPAIGN}'
        GROUP BY date
        ORDER BY date
    """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)

def get_fb_daily_data(agent_code, channel_code, is_day=True, target_date=None, include_today=True, level=LEVEL_CAMPAIGN, camp_id=None):
    """
    获取指定日期正在运行的系列
        is_day: 是否日报
        target_date: 目标日期
        include_today: 是否包含今天的所有小时数据（当is_day=True时生效）
    """
    if level == LEVEL_AGENT_LINE:
        # 层级没有代理线
        level = LEVEL_CAMPAIGN

    # 构建基础查询条件
    base_conditions = f"""
                game_platform = '{agent_code}'
                AND level = '{level}'
            """

    if channel_code is not None and len(channel_code) > 0:
        base_conditions += f"""
                AND agent_line = '{channel_code}'
            """

    if camp_id is not None and len(camp_id) > 0:
        base_conditions += f"""
                AND campaign_id = '{camp_id}'
            """

    # 如果是日报，添加小时过滤条件
    if is_day:
        if include_today:
            if target_date is None:
                target_date = get_date_time_with_timezone(timezone_str='Asia/Kolkata')

            # 取最新日期的时报数据
            if camp_id is None:
                base_conditions += f"""
                                        AND (
                                            (hour(date) = 0)
                                            OR (DATE(date) = '{target_date}' 
                                                AND date = (
                                                    SELECT MAX(date) FROM ad_hourly_detail t2 
                                                    WHERE t2.agent_line = '{channel_code}'
                                                    AND t2.game_platform = '{agent_code}'
                                                    AND t2.level = '{level}'
                                                    AND DATE(t2.date) = '{target_date}'
                                            ))
                                        )
                                    """
            else:
                base_conditions += f"""
                                        AND (
                                            (hour(date) = 0)
                                            OR (DATE(date) = '{target_date}' 
                                                AND date = (
                                                    SELECT MAX(date) FROM ad_hourly_detail t2 
                                                    WHERE t2.agent_line = '{channel_code}'
                                                    AND t2.game_platform = '{agent_code}'
                                                    AND t2.campaign_id = '{camp_id}'
                                                    AND t2.level = '{level}'
                                                    AND DATE(t2.date) = '{target_date}'
                                            ))
                                        )
                                    """
        else:
            # 所有日期都只要hour=0的数据
            base_conditions += """
                AND hour(date) = 0
            """
    
    query = f"""
            SELECT * FROM ad_hourly_detail 
            WHERE 
                {base_conditions}
            ORDER BY date
            """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)


def get_data_by_hour(agent_code, channel_code, level=LEVEL_CAMPAIGN, target_date=None, end_date=None, camp_id=None, hour=None):
    """
    获取指定日期的时报数据, <= target_date
        target_date: 目标日期 (带小时)
        include_today: 是否包含今天的所有小时数据（当is_day=True时生效）
    """
    base_conditions = f"""
                    game_platform = '{agent_code}'
                    AND level = '{level}'
                """

    if channel_code is not None and len(channel_code) > 0:
        base_conditions += f"""
                    AND agent_line = '{channel_code}'
                """

    if camp_id is not None and len(camp_id) > 0:
        base_conditions += f"""
                    AND campaign_id = '{camp_id}'
                """

    if target_date is not None:
        date_conditions = f"""
                        AND (
                            (date(date) = '{target_date}' and hour(date) != 0)
                            or (date(date) = '{get_last_date_str(target_date)}' and hour(date) == 0)
                        )
                    """
        base_conditions += date_conditions

    if end_date is not None and target_date is None:
        date_conditions = f"""
                                AND date(date) <= '{end_date}'
                        """
        base_conditions += date_conditions

    if hour is not None:
        date_conditions = f"""
                                AND (date(date) == '{end_date}' and hour(date) <= '{hour}')
                        """
        base_conditions += date_conditions

    query = f"""
                SELECT 
                    game_platform, agent_line, campaign_name, date, amount_spent, budget, delivery_str, complete_registration, subscribe_website, purchases,
                    purchases_1dclick, purchase_values_1dclick, subscriptions_1dclick, subscriptions_value_1dclick, app_installs_1dclick, register_1dclick,
                    ROUND(
                            CASE
                                    WHEN complete_registration > 0 THEN CAST(amount_spent AS DOUBLE) / complete_registration
                                    ELSE 0
                            END,
                            2
                    ) AS reg_cost,  -- 注册成本
                    ROUND(
                            CASE
                                    WHEN complete_registration > 0 THEN CAST(subscribe_website AS DOUBLE) / complete_registration
                                    ELSE 0
                            END,
                            2
                    ) AS sub_rate,  -- 订阅率(付费率)
                    ROUND(
                            CASE
                                    WHEN subscribe_website > 0 THEN CAST(amount_spent AS DOUBLE) / subscribe_website
                                    ELSE 0
                            END,
                            2
                    ) AS sub_cost,  -- 订阅成本(首充成本)
                    ROUND(
                            CASE
                                    WHEN subscriptions_1dclick > 0 THEN CAST(purchase_values_1dclick AS DOUBLE) / subscriptions_1dclick
                                    ELSE 0
                            END,
                            2
                    ) AS 1d_arppu,  -- 1日内付费arppu
                    ROUND(
                            CASE
                                    WHEN subscriptions_1dclick > 0 THEN CAST(amount_spent AS DOUBLE) / subscriptions_1dclick
                                    ELSE 0
                            END,
                            2
                    ) AS 1d_sub_cost,   -- 1日内订阅成本(首充成本)
                    ROUND(
                            CASE
                                    WHEN subscriptions_1dclick > 0 THEN CAST(subscriptions_value_1dclick AS DOUBLE) / subscriptions_1dclick
                                    ELSE 0
                            END,
                            2
                    ) AS 1d_sub_arppu,   -- 1日内订阅arppu
                    ROUND(
                            CASE
                                    WHEN amount_spent > 0 THEN CAST(purchase_values_1dclick AS DOUBLE) / amount_spent
                                    ELSE 0
                            END,
                            2
                    ) AS 1d_purchase_roas,   -- 1日内购物roas
                    ROUND(
                            CASE
                                    WHEN amount_spent > 0 THEN CAST(purchases_value AS DOUBLE) / amount_spent
                                    ELSE 0
                            END,
                            2
                    ) AS purchase_roas   -- 购物roas
                FROM ad_hourly_detail 
                WHERE 
                    {base_conditions}
                ORDER BY date
                """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)

def get_data_by_day(agent_code, channel_code, level=LEVEL_CAMPAIGN, target_date=None, camp_id=None):
    """
    获取指定日期的日报数据, <= target_date
        target_date: 目标日期, 若为空, 则取所有
        include_today: 是否包含今天的所有小时数据（当is_day=True时生效）
    """
    base_conditions = f"""
                    game_platform = '{agent_code}'
                    AND level = '{level}'
                """

    if channel_code is not None and len(channel_code) > 0:
        base_conditions += f"""
                    AND agent_line = '{channel_code}'
                """

    if camp_id is not None and len(camp_id) > 0:
        base_conditions += f"""
                    AND campaign_id = '{camp_id}'
                """
    date_conditions = f"""
                    AND (
                        hour(date) == 0
                    )
                """
    if target_date is not None:
        date_conditions += f"""
                date(date) == '{target_date}'
                """

    base_conditions += date_conditions

    query = f"""
                SELECT 
                    game_platform, agent_line, campaign_name, date, amount_spent, budget, delivery_str, complete_registration, subscribe_website, purchases,
                    ROUND(
                            CASE
                                    WHEN complete_registration > 0 THEN CAST(amount_spent AS DOUBLE) / complete_registration
                                    ELSE 0
                            END,
                            2 -- 保留两位小数
                    ) AS reg_cost,
                    ROUND(
                            CASE
                                    WHEN complete_registration > 0 THEN CAST(subscribe_website AS DOUBLE) / complete_registration
                                    ELSE 0
                            END,
                            2 -- 保留两位小数
                    ) AS sub_rate,
                    ROUND(
                            CASE
                                    WHEN subscribe_website > 0 THEN CAST(amount_spent AS DOUBLE) / subscribe_website
                                    ELSE 0
                            END,
                            2 -- 保留两位小数
                    ) AS sub_cost
                FROM ad_hourly_detail 
                WHERE 
                    {base_conditions}
                ORDER BY date
                """

    bi_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(bi_data)

### 暂未使用, 待补充
def get_active_agent_lines(game_platform, target_date=None, filt_days=14):
    """获取有消耗的代理线列表，支持单个日期或日期列表"""
    try:
        query = f"""
            SELECT DISTINCT agent_line 
            FROM ad_hourly_detail 
            WHERE game_platform = '{game_platform}'
            AND amount_spent > 0
        """

        # 处理日期参数（支持字符串或列表）
        if target_date:
            if isinstance(target_date, list):
                # 日期列表：使用 IN 子句
                date_list = [f"'{date}'" for date in target_date]
                date_condition = f"DATE(date) IN ({', '.join(date_list)})"
            else:
                # 单个日期：使用 = 操作符
                date_condition = f"DATE(date) = '{target_date}'"
            
            query += f"""
                AND {date_condition} 
            """

        if filt_days > 0:
            query += f"""
                AND date >= CURRENT_DATE() - INTERVAL '{filt_days}' DAY;
            """

        agent_line_list = mysql_client.read(query, as_dict=True)
        return agent_line_list
    except Exception as e:
        traceback.print_exc()
        return []


if __name__ == "__main__":
    # 测试函数
    agent_code = "91bet"
    channel_code = "91bet-ZT-F1A-32"

    # 获取汇总数据
    # summary_data = get_fb_summary_data(agent_code, channel_code)
    # print("Summary Data:")
    # print(summary_data)

    # 获取日报数据
    daily_data = get_fb_daily_data(agent_code, channel_code, is_day=True, include_today=True, target_date="2025-08-05")
    print("\nDaily Data:")
    print(daily_data)