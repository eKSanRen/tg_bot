from const import LEVEL_CAMPAIGN, LEVEL_AD_SET, LEVEL_AD
from db.clients import mysql_client
from datetime import datetime, timedelta
import pandas as pd
import traceback

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.width', None)

"""
    注意：
        appsflyer表的[event_time]和[install_time]是UTC时区时间
"""

def get_event_filter_conditions(level, target_id):
    """
    根据 level 和 target_id 构建额外的 WHERE 条件
    """
    conditions = []
    if level == LEVEL_CAMPAIGN:
        conditions.append(f"af_c_id = '{target_id}'")
    elif level == LEVEL_AD_SET:
        conditions.append(f"af_adset_id = '{target_id}'")
    elif level == LEVEL_AD:
        conditions.append(f"af_ad_id = '{target_id}'")
    elif level == "all": # 如果有不按层级筛选的情况
        pass
    else:
        raise ValueError(f"Unsupported level: {level}. Supported levels are: {LEVEL_CAMPAIGN}, {LEVEL_AD_SET}, {LEVEL_AD}, 'all'.")

    # 将条件用 AND 连接起来
    if conditions:
        return "AND " + " AND ".join(conditions)
    return "" # 没有额外条件则返回空字符串

def get_af_data_query(agent_line, install_start_date, install_end_date, event_start_date, event_end_date, level, target_id):
    """
    构建完整的 SQL 查询语句
    """
    # 获取额外的过滤条件字符串
    additional_filter_sql = get_event_filter_conditions(level, target_id)

    # 将额外的过滤条件添加到 CTE 内部的 WHERE 子句中
    query = f"""
        WITH EventUsers AS (
            SELECT
                appsflyer_id,
                event_name,
                event_revenue -- 如果需要收入，也要选出来
            FROM
                appsflyer
            WHERE
                app_id LIKE '%{agent_line}%'
                AND install_time BETWEEN '{install_start_date}' AND '{install_end_date}'
                AND event_time BETWEEN '{event_start_date}' AND '{event_end_date}'
                AND event_name IN ('af_purchase', 'af_complete_registration', 'af_subscribe')
                {additional_filter_sql} -- 在这里插入额外的过滤条件
        )
        SELECT
            SUM(CASE WHEN event_name = 'af_purchase' THEN event_revenue ELSE 0 END) AS sum_purchase_revenue,
            COUNT(DISTINCT CASE WHEN event_name = 'af_purchase' THEN appsflyer_id ELSE NULL END) AS paying_users_purchase,
            COUNT(DISTINCT CASE WHEN event_name = 'af_complete_registration' THEN appsflyer_id ELSE NULL END) AS unique_users_registration,
            COUNT(DISTINCT CASE WHEN event_name = 'af_subscribe' THEN appsflyer_id ELSE NULL END) AS unique_users_subscribe
        FROM
            EventUsers;
    """
    return query

def get_af_between_date_camp_data2(game_platform, agent_line, level, target_id, install_start_date='2025-06-27', install_end_date='2025-06-27', event_start_date='2025-06-27', event_end_date='2025-06-28'):
    # 直接生成完整的查询
    full_query = get_af_data_query(agent_line, install_start_date, install_end_date, event_start_date, event_end_date, level, target_id)
    af_data = mysql_client.read(full_query, as_dict=True)
    return pd.DataFrame(af_data)

def get_af_between_date_camp_data(game_platform, agent_line, level, target_id, install_start_date='2025-06-27', install_end_date='2025-06-27', event_start_date='2025-06-27', event_end_date='2025-06-28'):
    """
    获取两个日期之间的唯一付费用户数
    """
    query = f"""
        SELECT
            sum(event_revenue) as sum_revenue,
            COUNT(DISTINCT appsflyer_id) AS paying_users,
            COUNT(*) AS purchase_count 
--                 *
        FROM appsflyer
        WHERE 
            app_id like '%{agent_line}%'
            AND
            install_time BETWEEN '{install_start_date}' AND '{install_end_date}'
            AND
            event_time BETWEEN '{event_start_date}' AND '{event_end_date}'
            AND
            event_name = 'af_purchase'
    """

    if level == LEVEL_CAMPAIGN:
        query += f"""
            AND af_c_id = '{target_id}'
        """
    elif level == LEVEL_AD_SET:
        query += f"""
            AND af_adset_id = '{target_id}'
        """
    elif level == LEVEL_AD:
        query += f"""
            AND af_ad_id = '{target_id}'
        """
    else:
        raise ValueError(f"Unsupported level: {level}. Supported levels are: {LEVEL_CAMPAIGN}, {LEVEL_AD_SET}, {LEVEL_AD}.")

    af_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(af_data)

def get_af_data_by_install_date(agent_code, channel_code, camp_id=None, install_date=None, event_date=None):
    """
    获取两个日期之间的唯一付费用户数
    """
    query = f"""
        SELECT
            *
        FROM appsflyer
        WHERE 
            event_name = 'af_purchase'
    """

    if channel_code is not None:
        query += f"""
            AND app_id like '%{channel_code}%'
        """

    if camp_id is not None:
        query += f"""
            AND af_c_id = '{camp_id}'
        """

    if install_date is not None:
        query += f"""
            AND date(install_time_with_timezone) = '{install_date}'
        """

    if event_date is not None:
        query += f"""
            AND date(event_time_with_timezone) >= '{install_date}' and date(event_time_with_timezone) <= '{event_date}'
        """

    af_data = mysql_client.read(query, as_dict=True)
    return pd.DataFrame(af_data)

def write_ad_advance_detail(df: pd.DataFrame):
    """
    插入表ad_advance_detail数据
    
    参数:
        df: 包含广告详情数据的DataFrame
    
    返回:
        bool: 插入是否成功
    """
    try:
        if df is None or df.empty:
            print("DataFrame为空，无法插入数据")
            return False
            
        # 处理NULL值
        df_clean = df.fillna(0)
        
        # 确保日期类型正确
        if 'install_date' in df_clean.columns and not pd.api.types.is_datetime64_any_dtype(df_clean['install_date']):
            try:
                df_clean['install_date'] = pd.to_datetime(df_clean['install_date'])
            except:
                pass  # 如果转换失败，保持原样
        
        # 使用原始的write_df方法
        result = mysql_client.write_df(df_clean, 'ad_advance_detail')
        print(f"成功插入数据到ad_advance_detail表")
        return True
    except Exception as e:
        print(f"插入ad_advance_detail数据失败: {e}")
        traceback.print_exc()
        return False

